# secaudit — control catalogue

Every control has an **ID**. The report's coverage matrix lists **every ID** with `FAIL` / `PASS` / `N/A` / `NOT CHECKED` — no ID may be silently dropped.
`How` = what to grep/read/run. `Bad` = what counts as a finding. Default severity in brackets; adjust with context (exposed to external users? regulator data?).

Severity scale: **CRITICAL** (unauthenticated or cross-tenant access to data, RCE, leaked live secret) · **HIGH** (authenticated privilege escalation, injection behind auth, token validation weakened) · **MEDIUM** (defence-in-depth missing, info leak) · **LOW** (hardening) · **INFO**.

---

## KC — Keycloak / identity provider configuration

Sources: realm exports (`*realm*.json`), Ansible/Terraform Keycloak playbooks, `kcadm` scripts, docker-compose Keycloak env, Helm values. If only a live Keycloak is available, read it with `kcadm.sh get realms/<r>` / `get clients -r <r>` (read-only).

| ID | Control | How | Bad |
|---|---|---|---|
| KC-01 | Implicit flow disabled | client `implicitFlowEnabled` | `true` on any client [HIGH] |
| KC-02 | Direct access grants (ROPC password grant) off for front/public clients | `directAccessGrantsEnabled` | `true` on a browser/public client [HIGH]; on confidential client without justification [MEDIUM] |
| KC-03 | PKCE S256 enforced for public clients | client attribute `pkce.code.challenge.method` + front keycloak-js `pkceMethod: 'S256'` | missing on public client [HIGH] |
| KC-04 | Redirect URIs exact | `redirectUris` | `*`, `/*` on bare host, `http://` in non-local env, foreign domains [HIGH] |
| KC-05 | Web origins strict | `webOrigins` | `*` [HIGH]; `+` acceptable only if redirect URIs are strict |
| KC-06 | Public vs confidential correct | `publicClient`, `bearerOnly` | backend/API client is public [HIGH]; SPA is confidential with secret shipped to browser [CRITICAL] |
| KC-07 | Client secrets not in repo | grep `secret`, `clientSecret`, `credentials` in realm files, yml, ansible | plaintext secret committed (outside encrypted vault) [CRITICAL if non-local env, LOW if clearly local-only dev value] |
| KC-08 | Service accounts least privilege | `serviceAccountsEnabled` + roles assigned to `service-account-*` | realm-management / admin roles, or roles of other apps [HIGH] |
| KC-09 | Full scope allowed off | client `fullScopeAllowed` | `true` → every realm role lands in the token [MEDIUM] |
| KC-10 | Audience restricted | audience mapper on client / `aud` check on resource server (see TK-03) | token for client A accepted by API B [HIGH] |
| KC-11 | Token lifespans short | realm `accessTokenLifespan` (≤ 300 s), `ssoSessionIdleTimeout`, `ssoSessionMaxLifespan`, `offlineSessionIdleTimeout`, client overrides | access token > 15 min [MEDIUM], > 1 h [HIGH]; offline tokens enabled without need [MEDIUM] |
| KC-12 | Refresh token rotation | realm `revokeRefreshToken: true`, `refreshTokenMaxReuse: 0` | reusable refresh tokens [MEDIUM] |
| KC-13 | Brute-force protection | realm `bruteForceProtected` | `false` [HIGH] for external realm |
| KC-14 | Password policy | realm `passwordPolicy` | empty / weak (length < 12, no history) [MEDIUM] |
| KC-15 | SSL required | realm `sslRequired` | `none` in non-local env [HIGH] |
| KC-16 | Self-registration / unverified email | `registrationAllowed`, `verifyEmail`, `loginWithEmailAllowed` + `duplicateEmailsAllowed` | registration open on a regulated app [HIGH]; duplicate emails [MEDIUM] |
| KC-17 | Events & admin events logged | `eventsEnabled`, `adminEventsEnabled` | off [MEDIUM] |
| KC-18 | Admin console not exposed publicly | reverse-proxy config, Keycloak `hostname-admin`, ingress paths `/admin` | admin reachable from internet [HIGH] |
| KC-19 | Default admin credentials | compose/env `KEYCLOAK_ADMIN`, `KC_BOOTSTRAP_ADMIN_*` | `admin/admin` outside local [CRITICAL] |
| KC-20 | Role/group mappings sane | group→role mappings, default roles (`default-roles-<realm>`) | privileged role in default roles [CRITICAL]; external group mapped to internal role [CRITICAL] |
| KC-21 | Realm separation enforced | which realm each backend trusts (issuer) | internal API accepts tokens of the external realm [CRITICAL] |
| KC-22 | Keycloak version / adapters | image tag; deprecated `keycloak-spring-boot-adapter` / `keycloak-spring-security-adapter` | EOL version with known CVEs [HIGH]; deprecated adapter [MEDIUM] |
| KC-23 | Identity brokering / first-broker-login | IdP configs, `trustEmail` | `trustEmail: true` on external IdP → account takeover [HIGH] |
| KC-24 | Mappers don't leak / don't trust user-editable attributes | protocol mappers; user profile `attributes` editable by user | authorization reads a user-editable attribute (e.g. `company`) [CRITICAL] |

## TK — Token validation & lifecycle (resource servers)

| ID | Control | How | Bad |
|---|---|---|---|
| TK-01 | Signature verified against IdP keys | `spring.security.oauth2.resourceserver.jwt.issuer-uri` / `jwk-set-uri`; custom `JwtDecoder` beans | custom decoder that parses without verifying, `alg: none` accepted, HMAC with shared static key [CRITICAL] |
| TK-02 | Issuer validated | `issuer-uri` or `JwtValidators.createDefaultWithIssuer` | `jwk-set-uri` alone with a custom validator list that drops issuer [HIGH] |
| TK-03 | Audience validated | `spring.security.oauth2.resourceserver.jwt.audiences` (Boot ≥ 3.2) or custom `JwtClaimValidator("aud")` | no aud check [HIGH] — see KC-10 |
| TK-04 | Expiry validated, small clock skew | `JwtTimestampValidator(Duration)` | skew > 5 min, timestamp validator removed [HIGH] |
| TK-05 | Token only from `Authorization` header | `BearerTokenResolver.setAllowUriQueryParameter`, `setAllowFormEncodedBodyParameter` | `true` → tokens end up in access logs / Referer [MEDIUM] |
| TK-06 | Role extraction correct | `JwtAuthenticationConverter` / custom converter reading `realm_access.roles` / `resource_access.<client>.roles` | reads roles of **any** client in `resource_access` (role from client B grants access in A) [HIGH]; catches exception and grants default role [HIGH] |
| TK-07 | Identity taken from token, not request | `Authentication#getName`, `jwt.getSubject()` vs `@RequestParam userId`, `@RequestHeader("X-User")`, DTO `username` | caller-supplied identity trusted [CRITICAL] |
| TK-08 | Identity propagated across hops is re-verified | HTTP→RPC bridges, message headers, gateway headers (`X-Forwarded-User`, Rabbit header `username`, `token`) | downstream trusts a header/property it cannot verify (a client or another service can forge it) [CRITICAL]; forwarded JWT re-validated downstream = PASS |
| TK-09 | No hard-coded / committed tokens | run **jwt scan** below over repo **and** git history | any JWT/refresh/offline token committed [HIGH if unexpired or refresh/offline type, MEDIUM if expired access token from a real env, INFO if local dummy] |
| TK-10 | No long-lived static credentials replacing tokens | API keys, basic-auth in `application*.yml`, `httpBasic()` | static creds guarding prod endpoints [HIGH] |
| TK-11 | Logout / revocation works | front calls `keycloak.logout()`; back-channel logout URL on client | logout only clears local state [LOW] |
| TK-12 | Tokens not logged | grep `log.*(token|authorization|bearer)`, request-logging filters, `CommonsRequestLoggingFilter` with headers | Authorization header / token logged [HIGH] |

**jwt scan** (TK-09) — finds JWTs in the working tree and full history, decodes `exp`/`typ`/`iss`/`azp`, never prints the signature:

```bash
python3 <skill-dir>/jwt_scan.py <repo>          # working tree + git history
```

## AN — Authentication enforcement ("no access without a token")

| ID | Control | How | Bad |
|---|---|---|---|
| AN-01 | Deny by default | every `SecurityFilterChain` ends with `.anyRequest().authenticated()` (or `denyAll()`) | missing catch-all, `anyRequest().permitAll()` [CRITICAL] |
| AN-02 | `permitAll` list minimal | list every `permitAll()` / `requestMatchers(...).permitAll()` / `web.ignoring()` | business path, `/**`, `/api/**`, wildcard over-matching (`/public/**` that also matches data) [CRITICAL]; `web.ignoring()` on anything but static assets [HIGH] |
| AN-03 | Multiple filter chains ordered correctly | `@Order`, `securityMatcher` | a broad permissive chain shadows the strict one [CRITICAL] |
| AN-04 | Non-HTTP entry points authenticated | `@RabbitListener`, `@KafkaListener`, `@JmsListener`, `@MessageMapping` (WebSocket/STOMP), gRPC, scheduled endpoints exposed via RPC | listener executes business logic with no authenticated context or with a blanket "service" context regardless of caller [CRITICAL] |
| AN-05 | Actuator locked | `management.endpoints.web.exposure.include`, `management.server.port`, security rule for `/actuator/**` | `*` or `env`,`heapdump`,`threaddump`,`loggers`,`mappings`,`configprops`,`shutdown` reachable [CRITICAL for heapdump/env]; only `health`/`info` = PASS |
| AN-06 | API docs / dev consoles off in prod | `springdoc.*.enabled`, `spring.h2.console.enabled`, devtools dependency scope | Swagger UI / H2 console reachable in prod profile [MEDIUM / CRITICAL for H2] |
| AN-07 | SPA host endpoints | `/config`, `/env.js`, server-rendered config controllers | config endpoint leaks secrets / internal URLs [MEDIUM]; public config of client-id + realm only = PASS |
| AN-08 | Error path doesn't bypass | `/error` permitted + `server.error.include-*` | stack traces / messages / bound errors returned [MEDIUM] |
| AN-09 | **Dynamic proof** — every endpoint returns 401 without token, with garbage token, with `alg:none` token, with tampered signature, with expired token, with other-realm token | `bash <skill-dir>/probe.sh` (Phase 4) | any 2xx/3xx-to-data/5xx [CRITICAL for 2xx] |

## AZ — Authorization (annotations, hasPermission, IDOR)

| ID | Control | How | Bad |
|---|---|---|---|
| AZ-01 | Method security enabled | `@EnableMethodSecurity` (or legacy `@EnableGlobalMethodSecurity(prePostEnabled = true)`) in each module that uses `@PreAuthorize` | annotations present but no enabler → **all `@PreAuthorize` silently ignored** [CRITICAL]; `@Secured`/`@RolesAllowed` used without `securedEnabled`/`jsr250Enabled` [CRITICAL] |
| AZ-02 | **Every entry point annotated** | inventory every public method of `@RestController`/`@Controller`, every `@RabbitListener`/`@RabbitHandler`/other listener, every `@RabbitRestResource`-style interface method, every `@MessageMapping`; class-level annotation counts for all its methods | entry point with no `@PreAuthorize`/`@Secured`/`@RolesAllowed` (neither method nor class) [CRITICAL if external realm reachable, HIGH otherwise] |
| AZ-03 | **Object-level checks (`hasPermission`)** on every entry point that takes an object identifier (id, uid, companyUid, fundUid, requestId, documentId, path variable, DTO field) and is reachable by an external/tenant-scoped role | read each annotation's SpEL | role-only check (`hasRole('publicUser')`) on a method that loads/changes a tenant object by caller-supplied id → **IDOR/BOLA** [CRITICAL]; `hasPermission` on one parameter while another id parameter is unchecked [HIGH] |
| AZ-04 | PermissionEvaluator is fail-closed | read `PermissionEvaluator` impl(s) | unknown target type / permission string returns `true`; `null` target → `true`; exception swallowed → `true`; `default -> true` in switch [CRITICAL] |
| AZ-05 | Permission/type strings match the evaluator | collect every `hasPermission(…, 'Type', 'perm')` literal; compare with evaluator's handled values | typo / unhandled literal → falls into default branch (CRITICAL if default allows, HIGH-functional if denies) |
| AZ-06 | SpEL literals valid | role names in `hasRole`/`hasAnyRole` exist in Keycloak + converter prefix (`ROLE_`) | typo role (always false or never mapped), `hasAuthority('admin')` vs mapped `ROLE_admin` mismatch [HIGH]; `@PreAuthorize("true")`, `permitAll()` in annotation on non-public data [CRITICAL] |
| AZ-07 | Proxy pitfalls | annotated method is `private`/`final`/`static`, or called via `this.` from another method of same bean; annotation on interface but implementation in a different proxy mode | security annotation silently not applied [HIGH] |
| AZ-08 | Listener annotation actually evaluated | for `@RabbitListener` + `@PreAuthorize`: is a `SecurityContext` populated **before** the method-security interceptor runs? (custom aspect order, `@RunAs*` aspects, `@Order`) | context empty → depends: `AuthenticationCredentialsNotFoundException` (functional break) or context = privileged service user for every caller (escalation) [CRITICAL] |
| AZ-09 | Privilege elevation scoped | `RunAs`-style aspects, `SecurityContextHolder.setContext`, service-account calls | elevated context leaks past the method (not restored in `finally`), or elevation reachable from an external-role entry point without its own object check [CRITICAL] |
| AZ-10 | Vertical separation | which roles reach admin/support/back-office operations | external role allowed on internal op (`hasAnyRole('publicUser','support')` on a support action) [CRITICAL] |
| AZ-11 | List/search endpoints tenant-filtered | queries behind list endpoints filter by the caller's tenant from the token, `@PostFilter` or repository predicate | returns all tenants, or filters by a request parameter the caller controls [CRITICAL] |
| AZ-12 | Mass assignment | `@RequestBody` entity binding, DTOs mapped straight onto entities (MapStruct `toEntity` with no ignore) | client can set `id`, `companyUid`, `status`, `role`, `createdBy`, `validated` [HIGH] |
| AZ-13 | Workflow state enforced server-side | services check current status before transition (submitted → no edit) | transition guarded only in the frontend [HIGH] |
| AZ-14 | Frontend guards are not the control | React route guards, hidden buttons | backend endpoint relies on UI hiding [HIGH] (cross-check AZ-02/03) |
| AZ-15 | 403 vs 404 enumeration | exception mapping | distinguishes "exists but forbidden" from "doesn't exist" on external realm [LOW] |
| AZ-16 | Downloads / files authorized per object | file/document download endpoints, presigned URL generation; upload callbacks that attach a file to an object id sent by the client | URL generated without object check, guessable object keys, presigned TTL > 15 min [HIGH]; upload can overwrite another tenant's object [HIGH] |
| AZ-17 | Custom row-level filters are fail-closed | aspects / specifications / Querydsl predicates that add tenant filters (`*Predicate*Aspect`, `Specification`, Hibernate `@Filter`); read the "deny" constant and every fallback branch | "deny" expression that is actually always true (`asBoolean(true).eq(true)`, `1=1`, `cb.conjunction()`), missing mapping falls back to no filter, user without tenant gets unfiltered data [CRITICAL] |
| AZ-18 | Time-bound rights evaluated per request | end dates / validity windows in permission queries | `LocalDate.now()`/`Instant.now()` captured in a field, constructor or `@PostConstruct` → expired rights stay valid until restart [HIGH] |

**Inventory recipe (AZ-02/03)** — build a table, one row per entry point: `module | class#method | HTTP verb+path or queue | annotation (verbatim) | id params | verdict`. Grep starting points (adapt to stack):

```bash
rg -n --type java -e '@(Get|Post|Put|Patch|Delete|Request)Mapping' -e '@RabbitListener' -e '@RabbitHandler' -e '@MessageMapping' -e '@KafkaListener' -e '@JmsListener' -e '@RabbitRest[A-Za-z]*' <repo>
rg -n --type java -B3 -e 'public .*\(' <file>   # then read the annotations above each method
rg -n --type java '@EnableMethodSecurity|@EnableGlobalMethodSecurity' <repo>
rg -n --type java 'implements PermissionEvaluator' <repo>
```

Do it **exhaustively** (every row), not by sampling. Large repos: split by module across subagents, each returns its rows; merge.

## IN — Injection & input handling

| ID | Control | How | Bad |
|---|---|---|---|
| IN-01 | SQL built with parameters | `nativeQuery = true` with `+`/`concat`/`String.format`; `JdbcTemplate`/`EntityManager.createQuery` with concatenation; `ORDER BY ${…}` / sort field from request | user input concatenated [CRITICAL]; sort/column from request without whitelist [HIGH] |
| IN-02 | No SpEL / OGNL / template evaluation of user input | `SpelExpressionParser.parseExpression(var)`, FreeMarker/Thymeleaf templates built from user strings, `?interpret` | RCE [CRITICAL] |
| IN-03 | No OS command injection | `Runtime.exec`, `ProcessBuilder`, `child_process` | user input reaches command [CRITICAL] |
| IN-04 | Path traversal | file/object names from request used in `Paths.get`, `new File`, MinIO/S3 object keys, ZIP extraction (Zip Slip) | `../` reachable [HIGH] |
| IN-05 | XML parsers hardened (XXE) | `DocumentBuilderFactory`, `SAXParserFactory`, `XMLInputFactory`, `TransformerFactory`, POI/docx parsing | external entities not disabled [HIGH] |
| IN-06 | Unsafe deserialization | `ObjectInputStream`, Jackson `activateDefaultTyping`/`@JsonTypeInfo(use = CLASS)`, Rabbit `SimpleMessageConverter` accepting Java serialization without `allowedListPatterns`, XStream, SnakeYAML `new Yaml()` on input | RCE [CRITICAL] |
| IN-07 | SSRF | outbound HTTP (`RestTemplate`, `WebClient`, `RestClient`, `URL.openStream`) with URL/host from request | user-controlled destination [HIGH] |
| IN-08 | Bean Validation on inputs | `@Valid`/`@Validated` on `@RequestBody`/RPC payloads; constraints on DTOs; max sizes on strings/lists | unvalidated payloads into business logic [MEDIUM] |
| IN-09 | Upload hardening | multipart limits (`spring.servlet.multipart.max-file-size`), content-type/extension whitelist, AV scan if required, stored outside webroot | unrestricted upload [HIGH] |
| IN-10 | Log injection / CRLF | user input logged raw, header values set from input, mail headers from input | [LOW–MEDIUM] |
| IN-11 | CSV/Excel formula injection | export features writing user strings starting with `= + - @` | [LOW] |
| IN-12 | ReDoS | `Pattern.compile` on user input, nested quantifiers on user strings | [MEDIUM] |
| IN-14 | Paging / sorting / dynamic filters bounded | `PageRequest.of(page, size)` from input, `Sort.by(param)`, Querydsl `@QuerydslPredicate` / `QuerydslBinderCustomizer`, GraphQL depth | no max `size` (bulk dump / DoS) [MEDIUM]; sort or filter on any property incl. nested/hidden ones (blind data inference) [MEDIUM]; no `excludeUnlistedProperties(true)` [MEDIUM] |
| IN-13 | Open redirect | `redirect:` + param, `sendRedirect(param)`, front `window.location = params.get(...)` | [MEDIUM] |

## FE — Frontend (SPA)

| ID | Control | How | Bad |
|---|---|---|---|
| FE-01 | No raw HTML sinks | `dangerouslySetInnerHTML`, `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `eval`, `new Function`, `href={userValue}` (`javascript:`) | user-controlled value reaches sink without sanitizer (DOMPurify) [HIGH] |
| FE-02 | Tokens not persisted in web storage | `localStorage`/`sessionStorage` `setItem(.*token`, keycloak-js `token` copied to storage, cookies set by JS | token in localStorage [MEDIUM] (XSS → takeover) |
| FE-03 | keycloak-js / OIDC client config | `init({ onLoad, pkceMethod: 'S256', checkLoginIframe, silentCheckSsoRedirectUri })`, `flow` | `flow: 'implicit'`, no PKCE [HIGH] |
| FE-04 | No secrets in the bundle | `.env*`, `REACT_APP_*`/`VITE_*`/`NEXT_PUBLIC_*` values, hard-coded keys | any secret (client secret, API key, password) [CRITICAL] |
| FE-05 | Source maps off in prod | `GENERATE_SOURCEMAP`, webpack `devtool`, `build.sourcemap` | prod source maps published [LOW] |
| FE-06 | Token refresh & expiry handled | `updateToken(min)` before calls, 401 interceptor | expired token reused / infinite retry [LOW] |
| FE-07 | Tokens/PII not logged | `console.log(.*(token|keycloak))` | [MEDIUM] |
| FE-08 | Third-party scripts | `<script src=` to CDNs without SRI | [LOW] |

## HD — Transport, headers, CORS, CSRF, session

| ID | Control | How | Bad |
|---|---|---|---|
| HD-01 | CORS strict | `CorsConfiguration`, `@CrossOrigin`, `allowedOrigins`, `allowedOriginPatterns`, `allowCredentials` | `*` with credentials [HIGH]; `*` on authenticated API [MEDIUM]; scattered `@CrossOrigin` [LOW] |
| HD-02 | CSRF appropriate to session model | `csrf().disable()` / `csrf(AbstractHttpConfigurer::disable)` | disabled on a **cookie/session**-authenticated app (`oauth2Login`, `formLogin`, session cookies) [HIGH]; disabled on pure stateless bearer API = PASS (state it) |
| HD-03 | Stateless where intended | `sessionCreationPolicy(STATELESS)` on bearer APIs | sessions created on APIs [LOW] |
| HD-04 | Security headers | Spring `headers()` defaults not disabled; reverse proxy adds HSTS, CSP, `X-Content-Type-Options`, `frame-ancestors`/`X-Frame-Options`, `Referrer-Policy` | `headers().disable()`, `frameOptions().disable()` without reason [MEDIUM]; no CSP on SPA host [MEDIUM] |
| HD-05 | Cookies hardened | `server.servlet.session.cookie.secure/http-only/same-site` | missing on session apps [MEDIUM] |
| HD-07 | Reverse proxy / gateway hardened | Traefik (`forwardedHeaders.insecure`, `api.insecure`, `dashboard`), nginx `real_ip_from`, Spring `server.forward-headers-strategy` | client can forge `X-Forwarded-For`/`-Proto`/`-Host` (trusted by app or logs) [MEDIUM]; proxy dashboard/API unauthenticated [HIGH]; security-header middleware not on every route [MEDIUM] |
| HD-06 | TLS everywhere outside local | `http://` URLs in non-local profiles (DB `sslmode`, Rabbit `ssl.enabled`, MinIO, inter-service, Keycloak) | plaintext in valid/prod [MEDIUM–HIGH] |

## SC — Secrets & configuration

| ID | Control | How | Bad |
|---|---|---|---|
| SC-01 | No plaintext secrets in tracked files | grep `password|passwd|secret|apikey|api_key|token|private_key|BEGIN .*PRIVATE` over `*.yml *.yaml *.properties *.json *.env *.xml *.sh *.tf Jenkinsfile docker-compose*` (exclude `target/ node_modules/`) | real secret for a non-local env [CRITICAL]; obvious local-dev default [LOW, but list it] |
| SC-02 | Vaults actually encrypted | every vault file starts with `$ANSIBLE_VAULT;` (or sops/sealed-secrets header) | plaintext vault / decrypted copy tracked [CRITICAL] |
| SC-03 | Git history clean | `git log -p --all -S'password' -- '*.yml' '*.properties'`, `gitleaks detect` if installed | secret removed from HEAD but still in history → must be **rotated** [HIGH] |
| SC-04 | Ignore rules cover secret files | `.gitignore` has `*.vault`, `.env`, `*.pem`, `*.p12`, `*.jks` | [LOW] |
| SC-05 | Prod profile hardening | `application-prod*.yml`: `show-sql`, `debug`, `logging.level.root=DEBUG`, `server.error.include-stacktrace`, devtools | any on [MEDIUM] |
| SC-06 | Default credentials on infra | compose / Helm: Rabbit `guest/guest`, MinIO `minioadmin`, Postgres `postgres/postgres`, Keycloak `admin/admin` | outside local [CRITICAL] |
| SC-08 | No weak/shared test accounts outside local | Keycloak user seeds (`users.json`, playbooks) and the environments they are applied to (`when: envir == ...`) | trivial passwords (`a`, `test`, `password`) on valid/prod realms [MEDIUM–HIGH] |
| SC-07 | Least-privilege DB/broker/storage accounts | DB user rights (owner? superuser?), Flyway user vs runtime user, Rabbit vhost permissions, MinIO bucket policies (`public`/`download`) | runtime user superuser / owner of all schemas [MEDIUM]; public bucket [CRITICAL] |

## MQ — Messaging / inter-service

| ID | Control | How | Bad |
|---|---|---|---|
| MQ-01 | Caller identity in RPC messages is verifiable | inspect how the HTTP→RPC bridge puts identity in the message (raw JWT vs username header) and how the listener reads it | listener trusts plain header/property any broker client can set [CRITICAL] (see TK-08) |
| MQ-02 | Broker access restricted | users/vhost/permissions in definitions.json / Ansible | any app can publish to another app's RPC queue with a shared user [HIGH] |
| MQ-03 | Message converter safe | see IN-06 | — |
| MQ-05 | Missing identity is refused | listener branch when the identity header/token is absent or null; producer side when the caller has no JWT | absent identity → "unsecure"/system code path instead of an error [HIGH] |
| MQ-04 | Reply-to / correlation not abusable | listener honours arbitrary `replyTo` | data exfiltration to attacker queue [MEDIUM] |

## DP — Dependencies, images, supply chain

| ID | Control | How | Bad |
|---|---|---|---|
| DP-01 | Backend deps free of known CVEs | `mvn -q org.owasp:dependency-check-maven:check` (slow, needs NVD), or `mvn versions:display-dependency-updates`, or `osv-scanner --lockfile` / `trivy fs`; read `pom.xml` for pinned old versions | HIGH/CRITICAL CVE in reachable lib [HIGH] |
| DP-02 | Frontend deps | `yarn audit --groups dependencies` / `npm audit --omit=dev` | HIGH/CRITICAL in runtime deps [HIGH]; devDeps only [LOW] |
| DP-03 | Containers | Dockerfile `USER` (non-root), pinned base image tag/digest, no secrets in `ENV`/`ARG` | root [MEDIUM]; `latest` tag [LOW]; secret in image [CRITICAL] |
| DP-04 | CI security gates | Jenkinsfile / `.gitlab-ci.yml`: Sonar quality gate incl. security hotspots, dependency scan, secret scan | none [MEDIUM] |
| DP-05 | Credentials in CI | `echo $SECRET`, `set -x` near secrets, credentials in plain pipeline env | [HIGH] |

## LG — Logging, audit, abuse

| ID | Control | How | Bad |
|---|---|---|---|
| LG-01 | Security events logged | authn failures, access denied (`AccessDeniedHandler`, `AuthenticationEntryPoint`), privilege changes | none [MEDIUM] |
| LG-02 | No PII / secrets in logs | grep logging statements with DTOs/entities `toString`, emails, IBAN, tokens | [MEDIUM] |
| LG-03 | Audit trail for sensitive business actions | who submitted / approved / changed delegation, timestamps, immutable | missing on regulator-facing actions [MEDIUM] |
| LG-06 | Audit actor derived server-side | fields like `lastSubmitter`, `createdBy`, `companyUid` written from request params/DTOs | client can record another company/user as actor [MEDIUM]; permission check validates only the first of several id values while the query uses all [HIGH] |
| LG-04 | Rate limiting / anti-automation | gateway / filter / Keycloak brute force | none on external realm endpoints [LOW–MEDIUM] |
| LG-05 | Concurrency / double submit | unique constraints, optimistic locking (`@Version`) on workflow entities | race produces duplicate or inconsistent state [MEDIUM] |

## TS — Security tests

| ID | Control | How | Bad |
|---|---|---|---|
| TS-01 | Security integration tests exist **per module** | grep tests for `spring-security-test` usage: `jwt()`, `@WithMockUser`, `with(jwt()`, `SecurityMockMvcRequestPostProcessors`, `status().isUnauthorized()`, `isForbidden()`, `AccessDeniedException` | module with entry points and no security IT [HIGH] |
| TS-02 | Coverage = every entry point | count entry points (AZ-02 inventory) vs entry points hit by a 401/403 test; ideal: **one parameterized test that enumerates `RequestMappingHandlerMapping` (and listeners) and asserts 401 without token** so new endpoints are covered automatically | partial coverage [MEDIUM]; list the uncovered rows |
| TS-03 | IDOR tests | tests calling with tenant A's token on tenant B's object, expecting 403 | none for AZ-03 rows [HIGH] |
| TS-04 | Role matrix tests | each endpoint × role (allowed / denied) | [MEDIUM] |
| TS-05 | PermissionEvaluator unit tests incl. unknown type/perm/null → false | find the evaluator's test class; check it asserts `false` for unknown target type, unknown permission, `null` target and exception paths | none [HIGH] (fail-closed unverified) |
| TS-06 | Tests actually run in CI | not `@Disabled`, not excluded in surefire/failsafe `<excludes>`, failsafe bound to `verify` in the pipeline, test profile does not disable security (`spring.security.enabled=false`, `@AutoConfigureMockMvc(addFilters = false)`, permit-all test config) | tests exist but security turned off in tests [HIGH] |

## AR — Architecture tests (ArchUnit or equivalent)

| ID | Control | How | Bad |
|---|---|---|---|
| AR-01 | ArchUnit present & running per module | `com.tngtech.archunit` dependency + `@AnalyzeClasses` / `ArchRule` tests, not disabled | absent [HIGH] — the only automated guard that a new endpoint can't ship without `@PreAuthorize` |
| AR-02 | Rule: every controller public method has a security annotation | see fix template in SKILL.md | missing [HIGH] |
| AR-03 | Rule: every listener method has a security annotation | same for `@RabbitListener`/`@RabbitHandler` | missing [HIGH] |
| AR-04 | Rule: external-role methods with id parameters use `hasPermission` | custom `ArchCondition` reading `PreAuthorize.value()` | missing [MEDIUM] |
| AR-05 | Rule: layering — controllers/listeners don't touch repositories directly | `layeredArchitecture()` | missing [LOW] |
| AR-06 | Rule: no forbidden APIs | no `Runtime.exec`, no `ObjectInputStream`, no `System.out`, no field `@Autowired` | missing [LOW] |
| AR-07 | Frozen violations reviewed | `FreezingArchRule` stores (`archunit_store`) | huge frozen backlog hiding real violations [MEDIUM] |

---

## Non-Java stacks — map the same IDs

| Stack | AN/AZ equivalents to inspect |
|---|---|
| Node/Express/Nest | global auth middleware order, `@UseGuards`, `@Public()` decorators, `passport-jwt` `ignoreExpiration`, `algorithms` option, `jsonwebtoken.verify` vs `decode` |
| Python (FastAPI/Django/Flask) | `Depends(get_current_user)` on every router, `@login_required`/DRF `permission_classes` + `DEFAULT_PERMISSION_CLASSES`, `jwt.decode(..., options={"verify_signature": False})` |
| .NET | `[Authorize]`, `[AllowAnonymous]`, `FallbackPolicy`, `TokenValidationParameters` (`ValidateAudience`, `ValidateLifetime`, `ClockSkew`) |
| Go | middleware chain per router group, `jwt.Parse` keyfunc checking `alg` |

Architecture-test equivalents: ArchUnitTS / dependency-cruiser (TS), import-linter / pytest-archon (Python), NetArchTest (.NET).
