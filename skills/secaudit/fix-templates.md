# secaudit — fix & test templates

Starting points for the **Fix — What** and **Test** sections of a finding, per stack. Pick the variant of the audited stack, adapt names, packages, roles, framework versions and test idioms to the repository (mirror an existing test of the same module), re-read the target file and show a real before/after. A stack not covered: apply the same principle with that stack's primitives (see the Stack guide in `checklist.md`). Never paste a template unchanged.

Names used below — `Order`, `orders`, `tenant`, `ROLE_customer`, `api.example` — are placeholders.

---

## T1 — Turn the authorization mechanism on (AZ-01)

**Spring**
```java
@Configuration
@EnableMethodSecurity // prePostEnabled by default; add securedEnabled / jsr250Enabled only if @Secured / @RolesAllowed are used
public class MethodSecurityConfig { }
```
**ASP.NET Core** — order matters:
```csharp
builder.Services.AddAuthorization();
app.UseAuthentication();
app.UseAuthorization();   // after UseRouting / before MapControllers
```
**NestJS** — guards declared with `@UseGuards` only run where applied; register the global ones:
```ts
providers: [{ provide: APP_GUARD, useClass: JwtAuthGuard }, { provide: APP_GUARD, useClass: RolesGuard }]
```

## T2 — Deny by default, explicit public list (AN-01/02/05)

**Spring**
```java
@Bean
SecurityFilterChain api(HttpSecurity http) throws Exception {
    return http
        .authorizeHttpRequests(auth -> auth
            .requestMatchers("/actuator/health", "/actuator/info").permitAll()
            .anyRequest().authenticated())
        .oauth2ResourceServer(rs -> rs.jwt(Customizer.withDefaults()))
        .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
        .csrf(AbstractHttpConfigurer::disable) // only because the API is stateless, bearer-token only
        .build();
}
```
```yaml
management:
  endpoints.web.exposure.include: health,info
  endpoint.health.show-details: never
```
**ASP.NET Core**
```csharp
builder.Services.AddAuthorization(o => o.FallbackPolicy = new AuthorizationPolicyBuilder().RequireAuthenticatedUser().Build());
// public endpoints opt out explicitly: [AllowAnonymous] or .AllowAnonymous()
```
**NestJS** — global guard + explicit `@Public()` opt-out:
```ts
export const IS_PUBLIC = 'isPublic';
export const Public = () => SetMetadata(IS_PUBLIC, true);

@Injectable()
export class JwtAuthGuard extends AuthGuard('jwt') {
  constructor(private reflector: Reflector) { super(); }
  canActivate(ctx: ExecutionContext) {
    const isPublic = this.reflector.getAllAndOverride<boolean>(IS_PUBLIC, [ctx.getHandler(), ctx.getClass()]);
    return isPublic ? true : super.canActivate(ctx);
  }
}
```
**Express** — auth before every router, public routes mounted explicitly before it:
```js
app.use('/health', healthRouter);   // public, nothing else
app.use(requireAuth);               // everything below needs a verified identity
app.use('/api', apiRouter);
```
**Django REST Framework**
```python
REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
}
# public views opt out explicitly: permission_classes = [AllowAny]
```
**FastAPI**
```python
app = FastAPI(dependencies=[Depends(get_current_user)])   # every route
public = APIRouter()                                        # mounted on a separate app/router without the dependency
```

## T3 — Verify signature, issuer, audience and expiry (TK-01..04)

**Spring**
```yaml
spring.security.oauth2.resourceserver.jwt:
  issuer-uri: ${OIDC_ISSUER}
  audiences: orders-api          # Spring Boot >= 3.2; otherwise the bean below
```
```java
@Bean
JwtDecoder jwtDecoder(@Value("${spring.security.oauth2.resourceserver.jwt.issuer-uri}") String issuer) {
    NimbusJwtDecoder decoder = JwtDecoders.fromIssuerLocation(issuer);
    decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(
        JwtValidators.createDefaultWithIssuer(issuer),           // includes the timestamp validator (60 s skew)
        new JwtClaimValidator<List<String>>("aud", aud -> aud != null && aud.contains("orders-api"))));
    return decoder;
}
```
**Node (`jose`)**
```js
const JWKS = createRemoteJWKSet(new URL(`${ISSUER}/.well-known/jwks.json`));   // or the issuer's jwks_uri
const { payload } = await jwtVerify(token, JWKS, {
  issuer: ISSUER, audience: 'orders-api', algorithms: ['RS256'], clockTolerance: 30,
});
```
**Node (`jsonwebtoken`)** — never `jwt.decode()` for trust decisions:
```js
jwt.verify(token, getKey, { algorithms: ['RS256'], issuer: ISSUER, audience: 'orders-api' }, cb);
```
**Python (PyJWT)**
```python
signing_key = jwks_client.get_signing_key_from_jwt(token).key
claims = jwt.decode(token, signing_key, algorithms=["RS256"], audience="orders-api", issuer=ISSUER, leeway=30)
```
**ASP.NET Core**
```csharp
builder.Services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme).AddJwtBearer(o => {
    o.Authority = issuer;
    o.TokenValidationParameters = new() {
        ValidateIssuer = true, ValidateAudience = true, ValidAudience = "orders-api",
        ValidateLifetime = true, ValidateIssuerSigningKey = true, ClockSkew = TimeSpan.FromSeconds(30) };
});
```
**Go (`golang-jwt/jwt/v5`)**
```go
tok, err := jwt.Parse(raw, keyFunc,
    jwt.WithValidMethods([]string{"RS256"}), jwt.WithIssuer(issuer), jwt.WithAudience("orders-api"), jwt.WithLeeway(30*time.Second))
```

## T4 — Map roles from this application only (TK-06)

**Spring** (Keycloak-style `resource_access`; other IdPs: the claim that holds this API's roles/scopes)
```java
@Bean
JwtAuthenticationConverter jwtAuthenticationConverter() {
    JwtAuthenticationConverter c = new JwtAuthenticationConverter();
    c.setJwtGrantedAuthoritiesConverter(jwt -> {
        Map<String, Object> access = jwt.getClaimAsMap("resource_access");
        Object client = access == null ? null : access.get("orders-api");   // ONLY this application's roles
        if (!(client instanceof Map<?, ?> m) || !(m.get("roles") instanceof Collection<?> roles)) return List.of();
        return roles.stream().map(r -> (GrantedAuthority) new SimpleGrantedAuthority("ROLE_" + r)).toList();
    });
    return c;
}
```
**Any stack** — the rule: read roles from the claim scoped to this API (`resource_access.<api>.roles`, `scp`/`scope` for this audience, a namespaced custom claim), return **no roles** on any parsing problem, never a default role.

## T5 — Object-level check on a handler that takes an id (AZ-03, AZ-11, AZ-16)

The fix binds the object to the caller: load it **scoped to the caller's tenant/owner taken from the token**, or check a policy, and answer 403/404 otherwise.

**Spring**
```java
// Before
@PreAuthorize("hasRole('customer')")
@GetMapping("/orders/{id}")
public OrderDto get(@PathVariable UUID id) { return service.get(id); }

// After
@PreAuthorize("hasRole('customer') and hasPermission(#id, 'Order', 'read')")
@GetMapping("/orders/{id}")
public OrderDto get(@PathVariable UUID id) { return service.get(id); }
```
Requires the `-parameters` compiler flag (Spring Boot's parent sets it) or `@P("id")`.

**Scoped query (any stack)** — often the simplest and safest fix:
```java
orderRepository.findByIdAndTenantId(id, currentUser.tenantId()).orElseThrow(NotFoundException::new);
```
```ts
const order = await prisma.order.findFirst({ where: { id, tenantId: req.user.tenantId } });
if (!order) throw new NotFoundException();
```
```python
order = get_object_or_404(Order, pk=pk, tenant=request.user.tenant)        # Django
# DRF: def get_queryset(self): return Order.objects.filter(tenant=self.request.user.tenant)
```
```csharp
var order = await db.Orders.SingleOrDefaultAsync(o => o.Id == id && o.TenantId == User.TenantId());
if (order is null) return NotFound();
// or resource-based: (await authz.AuthorizeAsync(User, order, "OrderRead")).Succeeded
```
```ruby
@order = policy_scope(Order).find(params[:id])   # Pundit
```
```php
$this->authorize('view', $order);                 // Laravel policy
```

## T6 — Fail-closed authorization policy (AZ-04/05)

**Spring `PermissionEvaluator`**
```java
@Override
public boolean hasPermission(Authentication auth, Serializable targetId, String targetType, Object permission) {
    if (auth == null || targetId == null || targetType == null || permission == null) return false;
    try {
        return switch (targetType) {
            case "Order" -> orderPermissions.check(auth, targetId, permission.toString());
            case "Document" -> documentPermissions.check(auth, targetId, permission.toString());
            default -> {
                log.warn("Unknown permission target type {} — denied", targetType);
                yield false;
            }
        };
    } catch (RuntimeException e) {
        log.warn("Permission check failed for {}:{} — denied", targetType, targetId, e);
        return false;
    }
}
```
**TypeScript guard / policy**
```ts
canActivate(ctx: ExecutionContext): boolean {
  const required = this.reflector.get<string[]>('roles', ctx.getHandler());
  if (!required) return false;                       // no declared rule = deny, never allow
  const user = ctx.switchToHttp().getRequest().user;
  return !!user && required.some(r => user.roles?.includes(r));
}
```
Prefer constants for type / action names and a test asserting every literal used at call sites is handled (catches AZ-05 typos).

## T7 — Architecture guard rule: no handler without an authorization rule (AR-01..04)

**Java / Kotlin — ArchUnit**
```xml
<dependency>
  <groupId>com.tngtech.archunit</groupId>
  <artifactId>archunit-junit5</artifactId>
  <version><!-- current release --></version>
  <scope>test</scope>
</dependency>
```
```java
@AnalyzeClasses(packages = "com.example", importOptions = ImportOption.DoNotIncludeTests.class)
class SecurityArchitectureTest {

    @ArchTest
    static final ArchRule controller_methods_are_secured = methods()
        .that().areDeclaredInClassesThat().areAnnotatedWith(RestController.class)
        .and().arePublic()
        .should(beSecured());

    @ArchTest
    static final ArchRule listener_methods_are_secured = methods()
        .that().areAnnotatedWith(KafkaListener.class)      // and/or RabbitListener, JmsListener, SqsListener…
        .should(beSecured());

    private static ArchCondition<JavaMethod> beSecured() {
        return new ArchCondition<>("carry an authorization annotation (method or class)") {
            @Override
            public void check(JavaMethod m, ConditionEvents events) {
                boolean ok = m.isAnnotatedWith(PreAuthorize.class) || m.getOwner().isAnnotatedWith(PreAuthorize.class)
                          || m.isAnnotatedWith(PublicEndpoint.class);   // explicit, reviewed exception
                if (!ok) events.add(SimpleConditionEvent.violated(m, m.getFullName() + " has no authorization rule"));
            }
        };
    }
}
```
**TypeScript / NestJS** — a test over the discovered handlers (no extra tool needed):
```ts
it('every route handler is public on purpose or has roles', async () => {
  const app = await Test.createTestingModule({ imports: [AppModule] }).compile();
  const discovery = app.get(DiscoveryService), scanner = app.get(MetadataScanner), reflector = app.get(Reflector);
  const missing: string[] = [];
  for (const c of discovery.getControllers()) {
    const proto = Object.getPrototypeOf(c.instance);
    for (const name of scanner.getAllMethodNames(proto)) {
      const h = proto[name];
      if (!Reflect.getMetadata('path', h)) continue;           // not a route
      const ok = reflector.getAllAndOverride('isPublic', [h, c.metatype]) || reflector.getAllAndOverride('roles', [h, c.metatype]);
      if (!ok) missing.push(`${c.name}.${name}`);
    }
  }
  expect(missing).toEqual([]);
});
```
**Python** — a pytest over the route table (FastAPI shown; Django: walk `get_resolver().url_patterns` and check the view's `permission_classes`):
```python
def test_every_route_requires_auth_or_is_listed_public():
    public = {"/health", "/docs", "/openapi.json"}
    missing = [r.path for r in app.routes
               if getattr(r, "dependant", None) and r.path not in public
               and not any(d.call is get_current_user for d in r.dependant.dependencies)]
    assert missing == []
```
**.NET — NetArchTest**
```csharp
var result = Types.InAssembly(typeof(Program).Assembly)
    .That().Inherit(typeof(ControllerBase))
    .Should().HaveCustomAttribute(typeof(AuthorizeAttribute))
    .GetResult();
Assert.True(result.IsSuccessful, string.Join(", ", result.FailingTypeNames ?? []));
```
**Any language — Semgrep** as a CI rule when no architecture tool fits.

Legitimate exceptions → an explicit, reviewed marker (`@PublicEndpoint(reason = …)`, `@Public()`, `[AllowAnonymous]`) that the rule accepts — never a silent package exclusion. Existing violations → freeze/baseline them with a ticket to burn the list down.

## T8 — Test: every endpoint refuses anonymous callers (TS-01/02, static twin of AN-09)

**Spring (JUnit 5 + MockMvc)**
```java
@SpringBootTest
@AutoConfigureMockMvc
class EndpointsRequireAuthenticationIT {

    private static final Set<String> PUBLIC = Set.of("/actuator/health", "/actuator/info");

    @Autowired MockMvc mvc;
    @Autowired @Qualifier("requestMappingHandlerMapping") RequestMappingHandlerMapping mapping;

    @TestFactory
    Stream<DynamicTest> every_endpoint_rejects_anonymous() {
        return mapping.getHandlerMethods().keySet().stream().flatMap(info -> {
            Set<RequestMethod> verbs = info.getMethodsCondition().getMethods();
            List<HttpMethod> ms = (verbs.isEmpty() ? Stream.of(HttpMethod.GET) : verbs.stream().map(v -> HttpMethod.valueOf(v.name()))).toList();
            return info.getPatternValues().stream().filter(p -> !PUBLIC.contains(p)).flatMap(p -> ms.stream().map(m ->
                DynamicTest.dynamicTest(m + " " + p, () ->
                    mvc.perform(request(m, p.replaceAll("\\{[^}]+}", "1"))).andExpect(status().isUnauthorized()))));
        });
    }
}
```
**Express / NestJS (Jest + Supertest)** — enumerate the router stack (Express) or `DiscoveryService` (NestJS):
```ts
const routes = app.getHttpAdapter().getInstance()._router.stack
  .filter((l: any) => l.route)
  .flatMap((l: any) => Object.keys(l.route.methods).map(m => [m, l.route.path.replace(/:\w+/g, '1')]));
it.each(routes.filter(([, p]) => !PUBLIC.has(p)))('%s %s rejects anonymous', async (m, p) => {
  await request(app.getHttpServer())[m](p).expect(401);
});
```
**FastAPI / Django (pytest)**
```python
@pytest.mark.parametrize("route", [r for r in app.routes if hasattr(r, "methods") and r.path not in PUBLIC])
def test_rejects_anonymous(route, client):
    path = re.sub(r"\{[^}]+\}", "1", route.path)
    for method in route.methods - {"HEAD", "OPTIONS"}:
        assert client.request(method, path).status_code in (401, 403)
```
**ASP.NET Core (xUnit + `WebApplicationFactory`)** — enumerate `EndpointDataSource.Endpoints`, call each `RouteEndpoint` without credentials, assert 401.

New endpoints are covered automatically — that is the point. Never run it with security switched off in tests (TS-06).

## T9 — Tests: IDOR (tenant A cannot reach tenant B) and role matrix (TS-03/04)

**Spring**
```java
@Test
void customer_cannot_read_order_of_another_tenant() throws Exception {
    mvc.perform(get("/orders/{id}", ORDER_OF_TENANT_B)
            .with(jwt().jwt(j -> j.subject("user-of-tenant-a").claim("tenant", "A"))
                       .authorities(new SimpleGrantedAuthority("ROLE_customer"))))
       .andExpect(status().isForbidden());
}

@ParameterizedTest
@CsvSource({"ROLE_customer,403", "ROLE_support,200", "ROLE_auditor,403"})
void refund_role_matrix(String role, int expected) throws Exception {
    mvc.perform(post("/orders/{id}/refund", ORDER_ID).with(jwt().authorities(new SimpleGrantedAuthority(role))))
       .andExpect(status().is(expected));
}
```
**Jest + Supertest**
```ts
it('tenant A cannot read an order of tenant B', async () => {
  await request(app).get(`/orders/${orderOfTenantB.id}`).set('Authorization', `Bearer ${tokenFor({ tenant: 'A' })}`).expect(404);
});
```
**pytest (DRF)**
```python
def test_tenant_a_cannot_read_tenant_b_order(api_client, user_a, order_b):
    api_client.force_authenticate(user_a)
    assert api_client.get(f"/orders/{order_b.pk}/").status_code in (403, 404)
```

## T10 — Non-HTTP handler security test (AN-04, AZ-08, MQ-01)

```java
@SpringBootTest
class OrderEventsConsumerSecurityIT {
    @Autowired OrderEventsConsumer consumer;

    @Test
    void message_without_identity_is_rejected() {
        SecurityContextHolder.clearContext();
        assertThatThrownBy(() -> consumer.handle(eventWithoutIdentity()))
            .isInstanceOfAny(AuthenticationCredentialsNotFoundException.class, AccessDeniedException.class);
    }

    @Test
    void forged_identity_header_is_not_trusted() {
        assertThatThrownBy(() -> consumer.handle(eventWithHeader("X-User", "admin")))
            .isInstanceOf(AccessDeniedException.class);
    }
}
```
Calling the handler directly bypasses the transport, so also test the real path (publish through a Testcontainers broker with a forged identity) whenever MQ-01 is in doubt. Same idea in other stacks: invoke the consumer/handler with a missing and a forged identity and assert refusal.

## T11 — Authorization policy unit test: unknown / null is denied (TS-05)

```java
@Test
void unknown_type_null_target_and_bad_permission_are_denied() {
    Authentication auth = new TestingAuthenticationToken("u", "p", "ROLE_customer");
    assertThat(evaluator.hasPermission(auth, "X1", "NoSuchType", "read")).isFalse();
    assertThat(evaluator.hasPermission(auth, null, "Order", "read")).isFalse();
    assertThat(evaluator.hasPermission(auth, "X1", "Order", "noSuchPermission")).isFalse();
}
```
```ts
it('denies when no roles are declared or the user is missing', () => {
  expect(guard.canActivate(ctxWith({ roles: undefined, user: aCustomer }))).toBe(false);
  expect(guard.canActivate(ctxWith({ roles: ['admin'], user: undefined }))).toBe(false);
});
```

## T12 — Strict CORS (HD-01)

**Spring**
```java
@Bean
CorsConfigurationSource corsConfigurationSource(@Value("${app.cors.allowed-origins}") List<String> origins) {
    CorsConfiguration c = new CorsConfiguration();
    c.setAllowedOrigins(origins);            // explicit list per environment, never "*"
    c.setAllowedMethods(List.of("GET", "POST", "PUT", "DELETE"));
    c.setAllowedHeaders(List.of("Authorization", "Content-Type"));
    UrlBasedCorsConfigurationSource s = new UrlBasedCorsConfigurationSource();
    s.registerCorsConfiguration("/**", c);
    return s;
}
```
**Express / NestJS**
```ts
app.use(cors({ origin: ['https://app.example'], credentials: true, methods: ['GET', 'POST', 'PUT', 'DELETE'] }));
// NestJS: app.enableCors({ origin: ['https://app.example'], credentials: true })
```
**Django** (`django-cors-headers`)
```python
CORS_ALLOWED_ORIGINS = ["https://app.example"]   # never CORS_ALLOW_ALL_ORIGINS = True with credentials
```
**ASP.NET Core**
```csharp
builder.Services.AddCors(o => o.AddDefaultPolicy(p => p.WithOrigins("https://app.example").AllowCredentials().WithMethods("GET", "POST", "PUT", "DELETE")));
```

## T13 — Identity-provider client hardening (IP-01..06)

Express the fix in whatever manages the IdP (export file, Terraform, Ansible, CLI). The target values are the same everywhere: authorization-code flow only, PKCE S256 for public clients, no password grant, exact redirect URIs, explicit web origins, minimal scopes.

**Keycloak (realm export / `keycloak_client` module)**
```yaml
client_id: web-app
public_client: true
standard_flow_enabled: true
implicit_flow_enabled: false
direct_access_grants_enabled: false
full_scope_allowed: false
redirect_uris: ["https://app.example/callback"]   # exact, never "*"
web_origins: ["https://app.example"]
attributes:
  pkce.code.challenge.method: S256
```
**Auth0 (Terraform)**
```hcl
resource "auth0_client" "web" {
  app_type        = "spa"
  grant_types     = ["authorization_code", "refresh_token"]   # no "implicit", no "password"
  callbacks       = ["https://app.example/callback"]
  allowed_origins = ["https://app.example"]
  web_origins     = ["https://app.example"]
}
```
**Microsoft Entra ID (app manifest)**
```json
"oauth2AllowImplicitFlow": false,
"oauth2AllowIdTokenImplicitFlow": false,
"spa": { "redirectUris": ["https://app.example/callback"] }
```
For IdP-only findings, the **Checks** use `cmd` with a read-only CLI call piped to `grep` (e.g. `kcadm.sh get clients -r <realm> -q clientId=web-app`, `auth0 apps show <id> --json`, `az ad app show --id <id>`).

## T14 — Frontend: safe rendering and token storage (FE-01/02/04)

**React**
```tsx
// Before
<div dangerouslySetInnerHTML={{ __html: comment.body }} />
// After — render as text, or sanitize when HTML is a real requirement
<div>{comment.body}</div>
<div dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(comment.body) }} />
```
**Angular**
```ts
// Before
this.html = this.sanitizer.bypassSecurityTrustHtml(comment.body);
// After — let Angular sanitize: [innerHTML]="comment.body", or sanitize explicitly
this.html = this.sanitizer.sanitize(SecurityContext.HTML, comment.body);
```
**Vue**
```vue
<!-- Before --> <div v-html="comment.body"></div>
<!-- After  --> <div>{{ comment.body }}</div>   <!-- or v-html="DOMPurify.sanitize(comment.body)" -->
```
**URLs from users** — allow only `http(s):` before binding to `href` / `src`:
```ts
const safe = (u: string) => { try { return ['http:', 'https:'].includes(new URL(u, location.origin).protocol) ? u : '#'; } catch { return '#'; } };
```
**Token storage** — keep tokens in memory (OIDC library in-memory store) or move to a backend-for-frontend with `HttpOnly; Secure; SameSite` cookies; never `localStorage.setItem('token', …)`.

**Secrets in the bundle** — anything under `VITE_*` / `NEXT_PUBLIC_*` / `REACT_APP_*` / `NG_APP_*` / `environment.ts` is public: move the secret to the server side and call it through an authenticated backend endpoint.

## T15 — Security headers and cookies (HD-04/05)

**Express** — `helmet` plus an explicit CSP:
```js
app.use(helmet({ contentSecurityPolicy: { directives: { defaultSrc: ["'self'"], scriptSrc: ["'self'"], frameAncestors: ["'none'"] } } }));
app.use(session({ cookie: { secure: true, httpOnly: true, sameSite: 'lax' }, /* … */ }));
```
**Spring**
```java
http.headers(h -> h
    .contentSecurityPolicy(csp -> csp.policyDirectives("default-src 'self'; frame-ancestors 'none'"))
    .httpStrictTransportSecurity(hsts -> hsts.includeSubDomains(true).maxAgeInSeconds(31536000)));
```
**Django**
```python
SECURE_HSTS_SECONDS = 31536000
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
X_FRAME_OPTIONS = "DENY"
# CSP: django-csp (CSP_DEFAULT_SRC = ("'self'",)) or the reverse proxy
```
**nginx (reverse proxy)**
```nginx
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
add_header Content-Security-Policy "default-src 'self'; frame-ancestors 'none'" always;
add_header X-Content-Type-Options nosniff always;
add_header Referrer-Policy strict-origin-when-cross-origin always;
```

## T16 — Parameterized queries and allow-listed sorting (IN-01, IN-14)

```java
// Before
em.createNativeQuery("select * from orders where customer = '" + name + "' order by " + sort)
// After
private static final Set<String> SORTABLE = Set.of("createdAt", "total");
String column = SORTABLE.contains(sort) ? sort : "createdAt";
em.createNativeQuery("select * from orders where customer = :name order by " + column).setParameter("name", name);
```
```ts
// Before: prisma.$queryRawUnsafe(`SELECT * FROM orders WHERE customer = '${name}'`)
await prisma.$queryRaw`SELECT * FROM orders WHERE customer = ${name}`;      // tagged template = parameterized
```
```python
# Before: cursor.execute(f"SELECT * FROM orders WHERE customer = '{name}'")
cursor.execute("SELECT * FROM orders WHERE customer = %s", [name])
```
```csharp
// Before: db.Orders.FromSqlRaw($"SELECT * FROM Orders WHERE Customer = '{name}'")
db.Orders.FromSqlInterpolated($"SELECT * FROM Orders WHERE Customer = {name}");
```
```go
// Before: db.Query(fmt.Sprintf("SELECT * FROM orders WHERE customer = '%s'", name))
db.Query("SELECT * FROM orders WHERE customer = $1", name)
```
Page size: clamp it (`size = min(size, 100)`) wherever it comes from the request.
