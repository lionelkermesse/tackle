# secaudit — fix & test templates (Spring Boot / Spring Security 6–7, JUnit 5)

Adapt package names, role names and Boot-version imports to the audited repo (Boot 4 moved test autoconfigure packages, e.g. `org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc`). Always re-read the target file and show a real before/after in the report; these are starting points, not copy-paste answers.

## T1 — Enable method security (AZ-01)

```java
@Configuration
@EnableMethodSecurity // prePostEnabled = true by default; add securedEnabled / jsr250Enabled only if @Secured / @RolesAllowed are used
public class MethodSecurityConfig { }
```

## T2 — Deny-by-default filter chain (AN-01/02/05)

```java
@Bean
SecurityFilterChain api(HttpSecurity http) throws Exception {
    return http
        .authorizeHttpRequests(auth -> auth
            .requestMatchers("/actuator/health", "/actuator/info").permitAll()
            .anyRequest().authenticated())
        .oauth2ResourceServer(rs -> rs.jwt(Customizer.withDefaults()))
        .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
        .csrf(AbstractHttpConfigurer::disable) // OK only because the API is stateless bearer-only
        .build();
}
```
```yaml
management:
  endpoints.web.exposure.include: health,info
  endpoint.health.show-details: never
```

## T3 — Issuer + audience + expiry validation (TK-02/03/04)

```yaml
spring.security.oauth2.resourceserver.jwt:
  issuer-uri: ${KEYCLOAK_URL}/realms/r-public
  audiences: app-api            # Boot >= 3.2; otherwise use the bean below
```
```java
@Bean
JwtDecoder jwtDecoder(@Value("${spring.security.oauth2.resourceserver.jwt.issuer-uri}") String issuer) {
    NimbusJwtDecoder decoder = JwtDecoders.fromIssuerLocation(issuer);
    decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(
        JwtValidators.createDefaultWithIssuer(issuer),            // includes JwtTimestampValidator (60 s skew)
        new JwtClaimValidator<List<String>>("aud", aud -> aud != null && aud.contains("app-api"))));
    return decoder;
}
```

## T4 — Role converter scoped to one client (TK-06)

```java
@Bean
JwtAuthenticationConverter jwtAuthenticationConverter() {
    JwtAuthenticationConverter c = new JwtAuthenticationConverter();
    c.setJwtGrantedAuthoritiesConverter(jwt -> {
        Map<String, Object> access = jwt.getClaimAsMap("resource_access");
        Object client = access == null ? null : access.get("app-service"); // ONLY this client's roles
        if (!(client instanceof Map<?, ?> m) || !(m.get("roles") instanceof Collection<?> roles)) return List.of();
        return roles.stream().map(r -> (GrantedAuthority) new SimpleGrantedAuthority("ROLE_" + r)).toList();
    });
    return c;
}
```

## T5 — Object-level check on an external-role entry point (AZ-03)

```java
// Before
@PreAuthorize("hasRole('publicUser')")
public FundDto getFund(String fundUid) { ... }

// After
@PreAuthorize("hasRole('publicUser') and hasPermission(#fundUid, 'Fund', 'read')")
public FundDto getFund(String fundUid) { ... }
```
Requires `-parameters` compiler flag (Spring Boot parent sets it) or `@P("fundUid")`.

## T6 — Fail-closed PermissionEvaluator (AZ-04/05)

```java
@Override
public boolean hasPermission(Authentication auth, Serializable targetId, String targetType, Object permission) {
    if (auth == null || targetId == null || targetType == null || permission == null) return false;
    try {
        return switch (targetType) {
            case "Fund" -> fundPermissions.check(auth, targetId, permission.toString());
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
Prefer constants (`PermissionTargets.FUND`) referenced in SpEL via `T(...)` or an ArchUnit/unit test that asserts every literal used in `@PreAuthorize` is handled (catches AZ-05 typos).

## T7 — ArchUnit: no unsecured entry point (AR-01..04)

```xml
<dependency>
  <groupId>com.tngtech.archunit</groupId>
  <artifactId>archunit-junit5</artifactId>
  <version>1.4.1</version>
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
        .that().areAnnotatedWith(RabbitListener.class)
        .or().areAnnotatedWith(RabbitHandler.class)
        .should(beSecured());

    @ArchTest
    static final ArchRule external_methods_with_ids_check_object_permission = methods()
        .that().areAnnotatedWith(PreAuthorize.class)
        .should(new ArchCondition<>("use hasPermission when reachable by publicUser and taking arguments") {
            @Override
            public void check(JavaMethod m, ConditionEvents events) {
                String spel = m.getAnnotationOfType(PreAuthorize.class).value();
                if (spel.contains("publicUser") && !m.getRawParameterTypes().isEmpty() && !spel.contains("hasPermission")) {
                    events.add(SimpleConditionEvent.violated(m, m.getFullName() + " — publicUser without hasPermission: " + spel));
                }
            }
        });

    private static ArchCondition<JavaMethod> beSecured() {
        return new ArchCondition<>("be annotated with @PreAuthorize (on method or class)") {
            @Override
            public void check(JavaMethod m, ConditionEvents events) {
                boolean ok = m.isAnnotatedWith(PreAuthorize.class) || m.getOwner().isAnnotatedWith(PreAuthorize.class);
                if (!ok) events.add(SimpleConditionEvent.violated(m, m.getFullName() + " has no @PreAuthorize"));
            }
        };
    }
}
```
Legit exceptions → an explicit allow-list annotation (e.g. `@PublicEndpoint` with a reason) that the rule accepts, never a silent package exclusion. Existing violations → `FreezingArchRule.freeze(rule)` and a ticket to burn the store down.

## T8 — IT: every HTTP endpoint rejects anonymous callers (TS-01/02, AN-09 static twin)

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
            Stream<HttpMethod> methods = verbs.isEmpty() ? Stream.of(HttpMethod.GET) : verbs.stream().map(v -> HttpMethod.valueOf(v.name()));
            List<HttpMethod> ms = methods.toList();
            return info.getPatternValues().stream().filter(p -> !PUBLIC.contains(p)).flatMap(p -> ms.stream().map(m ->
                DynamicTest.dynamicTest(m + " " + p, () ->
                    mvc.perform(request(m, p.replaceAll("\\{[^}]+}", "1")))
                       .andExpect(status().isUnauthorized()))));
        });
    }
}
```
New endpoints are covered automatically — that is the point. Never run it with `addFilters = false` or a permit-all test security config (TS-06).

## T9 — IT: IDOR (tenant A cannot read tenant B) and role matrix (TS-03/04)

```java
@Test
void public_user_cannot_read_fund_of_another_company() throws Exception {
    mvc.perform(get("/funds/{uid}", FUND_OF_COMPANY_B)
            .with(jwt().jwt(j -> j.subject("user-of-company-a"))
                       .authorities(new SimpleGrantedAuthority("ROLE_publicUser"))))
       .andExpect(status().isForbidden());
}

@ParameterizedTest
@CsvSource({"ROLE_publicUser,403", "ROLE_support,200", "ROLE_opcUser,403"})
void support_action_role_matrix(String role, int expected) throws Exception {
    mvc.perform(post("/support/resync").with(jwt().authorities(new SimpleGrantedAuthority(role))))
       .andExpect(status().is(expected));
}
```

## T10 — Listener security test (AN-04, AZ-08)

```java
@SpringBootTest
class SubmissionRpcListenerSecurityIT {
    @Autowired SubmissionRpcListener listener;

    @Test
    void anonymous_call_is_rejected() {
        SecurityContextHolder.clearContext();
        assertThatThrownBy(() -> listener.getPage(params()))
            .isInstanceOfAny(AuthenticationCredentialsNotFoundException.class, AccessDeniedException.class);
    }

    @Test
    @WithMockUser(roles = "publicUser", username = "user-of-company-a")
    void other_company_request_is_rejected() {
        assertThatThrownBy(() -> listener.getPage(paramsForCompanyB()))
            .isInstanceOf(AccessDeniedException.class);
    }
}
```
Calling the bean method directly bypasses the transport, so also test the real path (send a message through Testcontainers RabbitMQ with a forged identity header) whenever MQ-01 is in doubt.

## T11 — PermissionEvaluator fail-closed unit test (TS-05)

```java
@Test
void unknown_type_null_target_and_bad_permission_are_denied() {
    Authentication auth = new TestingAuthenticationToken("u", "p", "ROLE_publicUser");
    assertThat(evaluator.hasPermission(auth, "X1", "NoSuchType", "read")).isFalse();
    assertThat(evaluator.hasPermission(auth, null, "Fund", "read")).isFalse();
    assertThat(evaluator.hasPermission(auth, "X1", "Fund", "noSuchPermission")).isFalse();
}
```

## T12 — CORS (HD-01)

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

## T13 — Keycloak client hardening (KC-01..05, realm JSON / Ansible `keycloak_client`)

```yaml
- name: web front client
  community.general.keycloak_client:
    client_id: web-app
    public_client: true
    standard_flow_enabled: true
    implicit_flow_enabled: false
    direct_access_grants_enabled: false
    full_scope_allowed: false
    redirect_uris: ["https://app.example/app/web-app/*"]   # exact host + path prefix, never "*"
    web_origins: ["https://app.example"]
    attributes:
      pkce.code.challenge.method: S256
```
