# secaudit — control catalogue

Every control has an **ID**. The report's coverage matrix lists **every ID** with `FAIL` / `PASS` / `N/A` / `NOT CHECKED` — no ID may be silently dropped. A control that cannot apply to the audited stack (no identity provider, no message broker, no frontend) is `N/A` with the reason.

- **Control** — what must hold, in stack-neutral terms.
- **How** — what to grep / read / run. Hints are given for the common stacks; the [Stack guide](#stack-guide) at the end says where each concept lives in each framework. The control is the requirement; the hint is only a starting point.
- **Bad** — what counts as a finding, with its default severity in brackets. Adjust with context: is it internet-facing? Does it hold personal, financial or health data? Is the flaw reachable by anonymous users or only by trusted staff?
- **Ref** — OWASP Top 10 2021 (`A01`…`A10`), OWASP API Security Top 10 2023 (`API1`…`API10`) and CWE. Each family also names its OWASP ASVS 5.0 chapter, for compliance mapping in the report.

Severity scale: **CRITICAL** (unauthenticated or cross-tenant access to data, remote code execution, leaked live secret) · **HIGH** (authenticated privilege escalation, injection behind authentication, token validation weakened) · **MEDIUM** (defence in depth missing, information leak) · **LOW** (hardening) · **INFO**.

---

## IP — Identity provider & OAuth 2 / OIDC configuration

ASVS: *OAuth and OIDC*. Applies when the app delegates login to an identity provider (Keycloak, Auth0, Okta, Microsoft Entra ID, AWS Cognito, Google, Ping, Authentik, Zitadel, a self-hosted OIDC server…). Sources: exported realm/tenant/app configuration (`*realm*.json`, Terraform/Pulumi/Ansible IdP resources, Auth0 deploy files, Entra app manifests), docker-compose / Helm values of a self-hosted IdP. A live IdP may be read with its admin CLI/API **read-only** (`kcadm.sh get`, `auth0 apps show`, `az ad app show`, `aws cognito-idp describe-user-pool-client`). No IdP in the stack → every IP control `N/A`.

| ID | Control | How | Bad | Ref |
|---|---|---|---|---|
| IP-01 | Implicit flow disabled | client/app grant types (`implicitFlowEnabled`, `grant_types`, `oauth2AllowImplicitFlow`, `AllowedOAuthFlows`) | implicit grant enabled on any client [HIGH] | A07 · CWE-287 |
| IP-02 | Password grant (ROPC) off for browser/public clients | `directAccessGrantsEnabled`, `password` in grant types | enabled on a browser/public client [HIGH]; on a confidential client without justification [MEDIUM] | A07 · CWE-522 |
| IP-03 | PKCE (S256) enforced for public clients | client PKCE setting + the frontend OIDC library option (`pkceMethod: 'S256'`, `usePkce`, `code_challenge_method`) | public client without PKCE, or `plain` method [HIGH] | A07 · CWE-345 |
| IP-04 | Redirect URIs exact | allowed callback / redirect URIs | `*`, wildcard host, `/*` on a bare host, `http://` outside local, foreign domains [HIGH] | A01 · CWE-601 |
| IP-05 | Allowed web origins strict | web origins / allowed origins of the IdP client | `*` [HIGH] | A05 · CWE-942 |
| IP-06 | Public vs confidential clients correct | client type, secret presence | API/back-end client is public [HIGH]; browser app uses a confidential client whose secret ships to the browser [CRITICAL] | A07 · CWE-798 |
| IP-07 | Client secrets not in the repository | grep `client_secret`, `clientSecret`, `secret`, `credentials` in IdP exports and app config | plaintext secret committed outside an encrypted secret store [CRITICAL for a non-local environment, LOW for an obvious local-only value] | A07 · CWE-798 |
| IP-08 | Machine / service accounts least privilege | client-credentials apps and service accounts with their granted roles/scopes | admin or IdP-management rights, or rights on other apps [HIGH] | A01 · CWE-250 |
| IP-09 | Tokens carry only the scopes/roles needed | "full scope", default scopes, role/claim mappers | every role of the tenant lands in every token [MEDIUM] | A01 · CWE-272 |
| IP-10 | Audience restricted | audience mapper / API identifier on the IdP **and** `aud` check on the resource server (see TK-03) | a token issued for client A is accepted by API B [HIGH] | A07 · API2 · CWE-863 |
| IP-11 | Token lifetimes short | access-token lifetime, session idle / max, refresh / offline token lifetime | access token > 15 min [MEDIUM], > 1 h [HIGH]; long-lived offline tokens without need [MEDIUM] | A07 · CWE-613 |
| IP-12 | Refresh-token rotation and reuse detection | rotation / "revoke refresh token" / reuse interval settings | reusable refresh tokens [MEDIUM] | A07 · CWE-613 |
| IP-13 | Brute-force / credential-stuffing protection | lockout, attack protection, bot detection settings | off on an internet-facing login [HIGH] | A07 · CWE-307 |
| IP-14 | Password policy (when the IdP holds passwords) | policy settings | length < 12 or no breached-password check where available [MEDIUM] | A07 · CWE-521 |
| IP-15 | HTTPS required | IdP "require HTTPS" settings, issuer URL scheme | HTTPS not required outside local [HIGH] | A02 · CWE-319 |
| IP-16 | Self-registration and email verification controlled | sign-up enabled, email verification, duplicate emails | open sign-up on an app that must not have it [HIGH]; login by unverified or duplicate email [MEDIUM] | A07 · CWE-287 |
| IP-17 | Login and admin events recorded | event / audit logging of the IdP | off [MEDIUM] | A09 · CWE-778 |
| IP-18 | IdP admin console not publicly reachable | reverse-proxy / ingress rules for the admin path, admin hostname | admin console reachable from the internet [HIGH] | A05 · CWE-284 |
| IP-19 | No default admin credentials | IdP bootstrap admin variables (`KEYCLOAK_ADMIN`, `KC_BOOTSTRAP_ADMIN_*`, seeded admin users) | default or trivial admin password outside local [CRITICAL] | A07 · CWE-1392 |
| IP-20 | Default roles and group mappings sane | default roles granted to every user, group → role mappings | privileged role granted by default [CRITICAL]; external group mapped to an internal role [CRITICAL] | A01 · CWE-269 |
| IP-21 | Tenant / audience separation enforced | which issuer(s) each API trusts | an internal API accepts tokens from the external/customer tenant or realm [CRITICAL] | A01 · CWE-863 |
| IP-22 | IdP and client libraries supported | IdP image/version, OIDC client libraries | end-of-life version with known CVEs [HIGH]; deprecated adapter library [MEDIUM] | A06 · CWE-1104 |
| IP-23 | Federation / social login does not trust unverified identity | external IdP configs, "trust email", account linking | email from an external IdP trusted for account linking → account takeover [HIGH] | A07 · CWE-287 |
| IP-24 | Authorization never relies on user-editable claims | claim mappers, user-profile attributes editable by the user | authorization reads an attribute the user can change (tenant, organisation, role) [CRITICAL] | A01 · CWE-639 |

## TK — Token & session validation

ASVS: *Self-contained Tokens*, *Session Management*. Applies to every API that accepts a bearer token (JWT or opaque) or a session cookie.

| ID | Control | How | Bad | Ref |
|---|---|---|---|---|
| TK-01 | Signature verified against trusted keys | Spring `issuer-uri`/`jwk-set-uri`; Node `jsonwebtoken.verify` / `jose.jwtVerify` vs `decode`; Python `jwt.decode(..., options=...)`; .NET `ValidateIssuerSigningKey`; Go `jwt.Parse` keyfunc | token parsed without verification, `alg: none` accepted, algorithm not pinned (RS/HS confusion), static shared HMAC key in code [CRITICAL] | A07 · API2 · CWE-347 |
| TK-02 | Issuer validated | issuer setting / validator list | issuer not checked [HIGH] | A07 · CWE-345 |
| TK-03 | Audience validated | `audiences` / `aud` validator / `ValidateAudience` / `audience` option | no audience check [HIGH] — see IP-10 | A07 · API2 · CWE-863 |
| TK-04 | Expiry validated, small clock skew | timestamp validator, `ignoreExpiration`, `ClockSkew`, `leeway` | expiry ignored or skew > 5 min [HIGH] | A07 · CWE-613 |
| TK-05 | Token accepted only from the `Authorization` header (or a hardened cookie) | query/form token options (`setAllowUriQueryParameter`, `access_token` query parsing, custom extractors) | token accepted in the URL → logs, history, Referer [MEDIUM] | A04 · CWE-598 |
| TK-06 | Roles / claims mapped from the right place | role converter / claims transformation / `getUser` middleware | roles of **any** client/app accepted (a role for app B grants access in A) [HIGH]; parsing error falls back to a default role [HIGH] | A01 · CWE-863 |
| TK-07 | Identity taken from the verified token or session, never from the request | handler code reading user id / tenant from query, body or header (`userId`, `X-User`, `tenantId`) instead of the principal | caller-supplied identity trusted [CRITICAL] | A01 · API1 · CWE-639 |
| TK-08 | Identity propagated between services is verifiable | gateway headers (`X-Forwarded-User`, `X-Auth-Request-*`), message headers, internal RPC calls | downstream trusts a header/property any client or service can forge [CRITICAL]; forwarded token re-validated downstream = PASS | A07 · CWE-290 |
| TK-09 | No committed tokens | **jwt scan** below over the working tree **and** git history | any JWT / refresh / offline token committed [HIGH if unexpired or a refresh/offline token, MEDIUM if an expired access token from a real environment, INFO for a local dummy] | A07 · CWE-798 |
| TK-10 | No static credentials replacing user tokens | API keys / basic auth in config, `httpBasic()`, hard-coded `x-api-key` checks | static shared credentials guard production endpoints [HIGH] | A07 · CWE-798 |
| TK-11 | Logout and revocation effective | frontend logout calls the IdP end-session endpoint; back-channel logout; server-side session invalidation | logout only clears local state while the token/session stays valid [LOW–MEDIUM] | A07 · CWE-613 |
| TK-12 | Tokens and session ids never logged | logging statements and request-logging middleware with headers/cookies | `Authorization` header, token or session id logged [HIGH] | A09 · CWE-532 |
| TK-13 | Server-side sessions hardened (session-based apps) | session id regenerated on login, idle and absolute timeouts, invalidation on password change | session fixation (id kept across login) [HIGH]; no timeout [MEDIUM] | A07 · CWE-384 · CWE-613 |

**jwt scan** (TK-09) — finds JWTs in the working tree and full history, decodes `exp`/`typ`/`iss`/`azp`, never prints the signature:

```bash
python3 <skill-dir>/jwt_scan.py <repo>          # working tree + git history
```

## AN — Authentication enforcement ("no access without authentication")

ASVS: *Authentication*, *API and Web Service*.

| ID | Control | How | Bad | Ref |
|---|---|---|---|---|
| AN-01 | Deny by default | the global rule ends in "authenticated" (Spring `anyRequest().authenticated()`; ASP.NET `FallbackPolicy`; NestJS global guard; DRF `DEFAULT_PERMISSION_CLASSES`; global middleware before every router) | no catch-all, or the catch-all permits everyone [CRITICAL] | A01 · API5 · CWE-862 |
| AN-02 | Public routes minimal and precise | every `permitAll`, `[AllowAnonymous]`, `@Public()`, `AllowAny`, unauthenticated router, `web.ignoring()`, skip-auth list | business path, `/**`, `/api/**`, a prefix that also matches data routes [CRITICAL]; authentication skipped entirely on anything but static assets [HIGH] | A01 · CWE-862 |
| AN-03 | Multiple auth chains / middleware ordered correctly | order of filter chains, middleware registration order, route groups | a permissive chain, or a route registered before the auth middleware, shadows the strict one [CRITICAL] | A01 · CWE-696 |
| AN-04 | Non-HTTP entry points authenticated | message consumers (Kafka, RabbitMQ, JMS, SQS, Pub/Sub, NATS), WebSocket / STOMP / Socket.IO, gRPC, GraphQL subscriptions, jobs fed by external input | business logic runs with no caller identity, or with a blanket privileged identity whatever the caller [CRITICAL] | A01 · CWE-306 |
| AN-05 | Management / diagnostics endpoints locked | Spring Actuator, Quarkus dev UI, Django debug toolbar, `/debug`, `/metrics`, profiler and detailed-health endpoints | env, heap dump, thread dump, config, shutdown or debug consoles reachable [CRITICAL for heap/env dumps]; only health/info = PASS | A05 · API8 · CWE-215 |
| AN-06 | API docs and dev consoles off in production | Swagger/OpenAPI UI, GraphiQL/Playground, database web consoles, `DEBUG=True`, dev tooling in the runtime image | reachable in the production configuration [MEDIUM; CRITICAL for database consoles] | A05 · API9 · CWE-489 |
| AN-07 | Frontend config endpoints leak nothing sensitive | `/config`, `/env.js`, server-rendered config, runtime public env | secrets or internal-only URLs exposed [MEDIUM]; public client id + issuer only = PASS | A05 · CWE-200 |
| AN-08 | Error handling does not leak or bypass | default error routes, `include-stacktrace`, debug error pages, unhandled-exception middleware | stack traces, SQL, internal messages returned to the client [MEDIUM]; error route skips auth and serves data [HIGH] | A05 · CWE-209 |
| AN-09 | **Dynamic proof** — every endpoint refuses: no token, garbage token, `alg:none` token, tampered signature, expired token, token from another issuer/tenant | `bash <skill-dir>/probe.sh` (Phase 7) | any 2xx / redirect-to-data / 5xx [CRITICAL for 2xx] | A07 · API2 · CWE-287 |
| AN-10 | GraphQL hardened (if used) | introspection in production, query depth / complexity limits, field-level auth in resolvers | introspection on in production [LOW]; no depth/complexity limit [MEDIUM]; resolvers without auth [CRITICAL] | A01 · API4 · CWE-770 |

## AC — Account & credential management

ASVS: *Authentication*. Applies when the application itself handles login, passwords, MFA or account recovery (no external IdP, or local accounts beside it). Fully delegated to an IdP → `N/A`; the IdP side is covered by IP.

| ID | Control | How | Bad | Ref |
|---|---|---|---|---|
| AC-01 | Passwords stored with a slow, salted hash | hashing code / library: bcrypt, scrypt, Argon2id, PBKDF2 with a high work factor | plaintext, reversible encryption, MD5/SHA-1/SHA-256 without key stretching [CRITICAL] | A02 · CWE-916 |
| AC-02 | Password policy and breached-password check | registration / change-password validation | length < 12 accepted, no breached-password check on an internet-facing app [MEDIUM] | A07 · CWE-521 |
| AC-03 | Login throttled | rate limiting / lockout on login, MFA and reset endpoints | unlimited attempts [HIGH] | A07 · API4 · CWE-307 |
| AC-04 | No account enumeration | responses and timing of login, sign-up and reset for existing vs unknown accounts | different message or status for an unknown user [LOW–MEDIUM] | A07 · CWE-204 |
| AC-05 | Password-reset tokens safe | token generation (CSPRNG, length), single use, expiry, bound to the account, sent only to the verified channel | predictable or reusable token, no expiry, token logged, reset link built from the `Host` header [HIGH] | A07 · CWE-640 |
| AC-06 | MFA where required, not bypassable | MFA enforcement on privileged accounts, remember-device, recovery codes, step-up for sensitive actions | MFA skippable by calling the next step directly [HIGH]; none for admin accounts of an internet-facing app [MEDIUM] | A07 · CWE-308 |
| AC-07 | Sensitive changes re-authenticate | change of email, password, MFA, payout or contact details | no re-authentication or confirmation [MEDIUM] | A07 · CWE-620 |
| AC-08 | Default / seeded accounts disabled outside local | seed scripts, migrations, fixtures applied to non-local environments | trivial or shared passwords (`admin`, `test`, `password`, `a`) on non-local environments [MEDIUM–HIGH] | A07 · CWE-1392 |

## AZ — Authorization (function level, object level, property level)

ASVS: *Authorization*. Covers OWASP API1 (BOLA), API3 (BOPLA) and API5 (BFLA).

| ID | Control | How | Bad | Ref |
|---|---|---|---|---|
| AZ-01 | Declarative authorization actually enabled | Spring `@EnableMethodSecurity`; NestJS guards registered; ASP.NET `AddAuthorization` + `UseAuthorization` order; DRF permission classes; Laravel policies registered | annotations/decorators present but the mechanism that evaluates them is off → **every check silently ignored** [CRITICAL] | A01 · API5 · CWE-862 |
| AZ-02 | **Every entry point has an explicit authorization decision** | inventory every route / handler / resolver / consumer (recipe below); controller- or router-level rules count for their handlers | entry point with no authorization rule on the handler nor on its controller/router [CRITICAL if reachable by external users, HIGH otherwise] | A01 · API5 · CWE-862 |
| AZ-03 | **Object-level checks** on every entry point that takes an object identifier (path/query parameter or body field: id, uuid, slug, tenant id, document id) and is reachable by a tenant-scoped or customer role | read each handler and its authorization rule / service call | role-only check on a handler that loads or changes an object by a caller-supplied id → **IDOR / BOLA** [CRITICAL]; one id checked while another id parameter is not [HIGH] | A01 · API1 · CWE-639 |
| AZ-04 | Authorization policies fail closed | permission evaluators, policy handlers, guards, voters, ABAC/OPA/Casbin policies | unknown type or action → allow, null target → allow, exception swallowed → allow, `default: return true` [CRITICAL] | A01 · CWE-280 |
| AZ-05 | Permission identifiers match what the policy handles | collect every permission / type / action literal used at call sites; compare with what the policy implements | typo or unhandled literal falls into the default branch [CRITICAL if the default allows, HIGH (functional) if it denies] | A01 · CWE-863 |
| AZ-06 | Role names and expressions valid | roles used in rules vs roles the token/session really carries (prefixes such as `ROLE_`, case) | rule can never match (typo) or matches everyone (`permitAll`, `"true"`, `[AllowAnonymous]` on private data) [CRITICAL for allow-all, HIGH otherwise] | A01 · CWE-863 |
| AZ-07 | Authorization not bypassed by framework mechanics | proxy/AOP limits (private, final, static or self-invoked methods), decorator on the wrong class, middleware not applied to a sub-router, route overriding | the rule is silently not applied [HIGH] | A01 · CWE-284 |
| AZ-08 | Non-HTTP handlers evaluate authorization with the caller's identity | consumer / scheduler code: is a caller identity established **before** the authorization check runs? | no identity → the check throws (functional break) or runs as a privileged service identity for every caller (escalation) [CRITICAL] | A01 · CWE-863 |
| AZ-09 | Privilege elevation scoped | run-as / impersonation / sudo helpers, service-account calls made on behalf of users | elevated identity leaks past the operation (not restored in `finally`), or reachable from a customer entry point without its own object check [CRITICAL] | A01 · CWE-269 |
| AZ-10 | Vertical separation (function level) | which roles reach admin, support, back-office and bulk operations | customer role allowed on an internal or admin operation [CRITICAL] | A01 · API5 · CWE-285 |
| AZ-11 | List / search / export endpoints scoped to the caller | queries behind collection endpoints filter by the caller's tenant/owner taken from the token or session | all tenants returned, or filtered by a parameter the caller controls [CRITICAL] | A01 · API1 · CWE-639 |
| AZ-12 | Mass assignment / property-level authorization | request bodies bound straight onto entities/models (`@RequestBody Entity`, `Model.create(req.body)`, `fields = '__all__'`, missing `[Bind]`, `$fillable`/`$guarded`), response DTOs exposing internal fields | client can set `id`, owner, tenant, `role`, `status`, `isAdmin`, price… [HIGH]; responses leak fields the caller may not see [MEDIUM] | A01 · API3 · CWE-915 |
| AZ-13 | Workflow state enforced server-side | services check the current state before a transition (submitted → not editable, paid → not refundable twice) | transition guarded only in the frontend [HIGH] | A04 · API6 · CWE-841 |
| AZ-14 | Frontend guards are not the control | route guards, hidden buttons, disabled fields | the backend relies on the UI hiding something [HIGH] (cross-check AZ-02/03) | A01 · CWE-602 |
| AZ-15 | Forbidden vs not-found does not enable enumeration | error mapping for objects of other tenants | "exists but forbidden" distinguishable from "does not exist" for external users [LOW] | A01 · CWE-204 |
| AZ-16 | Files and downloads authorized per object | download endpoints, presigned / signed URL generation, upload handlers attaching a file to a client-supplied object id | URL generated without an object check, guessable object keys, signed URL TTL > 15 min [HIGH]; upload can overwrite another tenant's object [HIGH] | A01 · API1 · CWE-639 |
| AZ-17 | Row-level / tenant filters fail closed | global query filters, ORM default scopes, database row-level security, repository predicates, filtering aspects | "deny" expression that is really always true (`1=1`, empty conjunction), missing mapping falls back to no filter, user without tenant sees everything [CRITICAL] | A01 · CWE-284 |
| AZ-18 | Time-bound rights evaluated per request | validity dates in permission checks | "now" captured once (field, constructor, startup, module-level constant) → expired rights stay valid until restart [HIGH] | A01 · CWE-613 |

**Inventory recipe (AZ-02/03)** — one row per entry point in `state/inventory.tsv`: `module ⇥ class#method or file:handler ⇥ verb+path / queue / operation ⇥ authorization rule (verbatim) ⇥ caller-supplied id params ⇥ verdict`. Starting points (use those of the stacks found in Phase 3; the Stack guide lists more):

```bash
# Java / Kotlin (Spring, Quarkus, Jakarta, Micronaut)
rg -n -e '@(Get|Post|Put|Patch|Delete|Request)Mapping' -e '@(GET|POST|PUT|PATCH|DELETE|Path)\b' -e '@(Kafka|Rabbit|Jms|Sqs)Listener' -e '@(Incoming|MessageMapping)\b' -e '@(Query|Mutation)Mapping' <repo>
# Node / TypeScript (Express, Fastify, Koa, NestJS, Next.js)
rg -n -e '\b(app|router|server|fastify)\.(get|post|put|patch|delete|all|route)\(' -e '@(Get|Post|Put|Patch|Delete|All)\(' -e '@(MessagePattern|EventPattern|SubscribeMessage|Resolver|Query|Mutation)\(' -e 'export (async )?function (GET|POST|PUT|PATCH|DELETE)\b' <repo>
# Python (Django, DRF, Flask, FastAPI)
rg -n -e '@(app|router|bp|blueprint)\.(get|post|put|patch|delete|route|api_route)\(' -e '\b(path|re_path)\(' -e 'class \w+\((\w+\.)?(APIView|ViewSet|ModelViewSet|GenericAPIView|View)\b' -e '@action\(' <repo>
# .NET (ASP.NET Core)
rg -n -e '\[(Http(Get|Post|Put|Patch|Delete)|Route)\b' -e '\.Map(Get|Post|Put|Patch|Delete|Methods)\(' -e ': (Controller|ControllerBase|Hub)\b' <repo>
# Go
rg -n -e '\.(HandleFunc|Handle|GET|POST|PUT|PATCH|DELETE|Group)\(' <repo>
# Ruby on Rails, PHP (Laravel, Symfony)
rg -n -e '^\s*(get|post|put|patch|delete|resources?)\b' -g 'routes.rb' <repo>
rg -n -e 'Route::(get|post|put|patch|delete|resource|apiResource)\(' -e '#\[Route\(' <repo>
```

Then read the authorization rule that applies to each handler (decorator / annotation, controller-level rule, router middleware, policy call in the body). Do it **exhaustively** (every row), not by sampling.

## IN — Injection & input handling

ASVS: *Encoding and Sanitization*, *Validation and Business Logic*, *File Handling*.

| ID | Control | How | Bad | Ref |
|---|---|---|---|---|
| IN-01 | SQL built with parameters | concatenation / interpolation / format into queries: native queries, `JdbcTemplate`, `EntityManager`, `knex.raw`, `sequelize.query`, `prisma.$queryRawUnsafe`, Django `raw`/`extra`, SQLAlchemy `text()` with f-strings, EF `FromSqlRaw`, Go `fmt.Sprintf` into `db.Query`; `ORDER BY` / column names from the request | user input concatenated [CRITICAL]; sort/column from the request without an allow-list [HIGH] | A03 · CWE-89 |
| IN-02 | NoSQL / LDAP / XPath queries safe | MongoDB queries built from request objects (`$where`, `$regex`, operator injection via JSON bodies), LDAP filters, XPath strings | user input changes the query structure [HIGH–CRITICAL] | A03 · CWE-943 · CWE-90 · CWE-643 |
| IN-03 | No OS command injection | `Runtime.exec`, `ProcessBuilder`, `child_process.exec`, `subprocess(..., shell=True)`, `os.system`, `Process.Start`, `exec.Command("sh","-c",…)` | user input reaches a command or shell [CRITICAL] | A03 · CWE-78 |
| IN-04 | No code / expression / template injection | SpEL/OGNL/EL evaluation of input, `eval`, `new Function`, `vm.runInContext`, Python `eval`/`exec`, server-side templates built from user strings (Jinja2 `from_string`, FreeMarker, Thymeleaf, Handlebars compile of input) | remote code execution [CRITICAL] | A03 · CWE-94 · CWE-917 · CWE-1336 |
| IN-05 | Path traversal prevented | file names / object keys from the request in file APIs, archive extraction (Zip Slip), static file serving with user paths | `../` or absolute paths reachable [HIGH] | A01 · CWE-22 |
| IN-06 | XML parsers hardened (XXE) | Java `DocumentBuilderFactory`/`SAXParserFactory`/`XMLInputFactory`, .NET `XmlReaderSettings.DtdProcessing`, Python `lxml` (`resolve_entities`), PHP libxml options, office-document parsers | external entities / DTDs not disabled [HIGH] | A05 · CWE-611 |
| IN-07 | No unsafe deserialization | Java `ObjectInputStream`, Jackson default typing / `@JsonTypeInfo(use = CLASS)`, XStream, SnakeYAML on input; Python `pickle` / `yaml.load` without `SafeLoader`; .NET `BinaryFormatter`, `TypeNameHandling` ≠ `None`; PHP `unserialize`; message converters accepting native serialization | attacker-controlled data deserialized into arbitrary types → RCE [CRITICAL] | A08 · CWE-502 |
| IN-08 | No SSRF | outbound HTTP clients (`RestTemplate`, `WebClient`, `fetch`, `axios`, `requests`, `HttpClient`, `http.Get`) and URL fetchers (webhooks, image/PDF renderers, importers) with a destination from the request | user-controlled destination without an allow-list; cloud metadata / internal endpoints reachable [HIGH] | A10 · API7 · CWE-918 |
| IN-09 | Input validated at the boundary | schema validation on request bodies and messages (Bean Validation `@Valid`, `class-validator` + `ValidationPipe`, `zod`/`joi`/`yup`, Pydantic, DRF serializers, FluentValidation / DataAnnotations), max lengths on strings and lists | unvalidated payloads reach business logic [MEDIUM] | A03 · API8 · CWE-20 |
| IN-10 | Uploads hardened | size limits, content type and extension checked on the content, storage outside the web root with generated names, malware scan where required, image re-encoding | unrestricted upload; executable or HTML/SVG served from the app origin [HIGH] | A04 · CWE-434 |
| IN-11 | No log / header / mail injection | user input written raw into logs, response headers, redirects or mail headers (CRLF) | [LOW–MEDIUM] | A09 · CWE-117 · CWE-113 |
| IN-12 | No CSV / spreadsheet formula injection | exports writing user strings starting with `= + - @` | [LOW] | A03 · CWE-1236 |
| IN-13 | No open redirect | redirects to a URL/host from the request (`redirect:` + param, `res.redirect(req.query.next)`, `return_to`, `window.location = params.get(...)`) | arbitrary external redirect [MEDIUM] | A01 · CWE-601 |
| IN-14 | Paging, sorting, filtering and batch sizes bounded | page size from input, dynamic sort/filter on any property, GraphQL depth/batching, bulk endpoints, `limit` params | no maximum size (bulk dump / DoS) [MEDIUM]; sort or filter on hidden properties (blind data inference) [MEDIUM] | API4 · CWE-770 |
| IN-15 | Regular expressions safe from ReDoS | regexes compiled from input, nested quantifiers applied to user strings, no timeout (`Regex` `MatchTimeout`, RE2) | catastrophic backtracking reachable [MEDIUM] | A03 · CWE-1333 |
| IN-16 | Prototype pollution prevented (JavaScript) | deep merge / `Object.assign` / `lodash.merge`/`set` with request objects, `__proto__` / `constructor` keys | pollution reachable from input [HIGH] | A03 · CWE-1321 |

## FE — Frontend (single-page apps and server-rendered UI)

ASVS: *Web Frontend Security*. React, Angular, Vue, Svelte, Next.js / Nuxt / SvelteKit, server templates. No frontend → `N/A`.

| ID | Control | How | Bad | Ref |
|---|---|---|---|---|
| FE-01 | No unsafe HTML / script sinks | React `dangerouslySetInnerHTML`; Angular `bypassSecurityTrust*`, `[innerHTML]` with untrusted data; Vue `v-html`; Svelte `{@html}`; `innerHTML`/`outerHTML`/`insertAdjacentHTML`/`document.write`; `eval`/`new Function`; `href`/`src` bound to user values (`javascript:` URLs); unescaped server templates (`|safe`, `{!! !!}`, `<%- %>`, `th:utext`, `Html.Raw`) | user-controlled value reaches a sink without sanitization (DOMPurify / framework sanitizer) [HIGH] | A03 · CWE-79 |
| FE-02 | Tokens not persisted in web storage | `localStorage`/`sessionStorage` writes of tokens, OIDC library storage options, cookies set by JS without `HttpOnly` | token readable by any script (XSS → account takeover) [MEDIUM]; backend-for-frontend with `HttpOnly` cookies = PASS | A04 · CWE-922 |
| FE-03 | OIDC client configured with code flow + PKCE | frontend OIDC library init (`keycloak-js`, `oidc-client-ts`, `@auth0/auth0-spa-js`, `angular-oauth2-oidc`, MSAL, Auth.js) | implicit flow, no PKCE, tokens in URL fragments kept in history [HIGH] | A07 · CWE-345 |
| FE-04 | No secrets in the bundle | `.env*` files, `REACT_APP_*`/`VITE_*`/`NEXT_PUBLIC_*`/`NG_APP_*`/`NUXT_PUBLIC_*` values, Angular `environment*.ts`, hard-coded keys | any secret (client secret, private API key, password) shipped to the browser [CRITICAL] | A05 · CWE-798 · CWE-540 |
| FE-05 | Source maps not published in production | `GENERATE_SOURCEMAP`, webpack `devtool`, Vite `build.sourcemap`, Angular `sourceMap`, Next `productionBrowserSourceMaps` | production source maps reachable [LOW] | A05 · CWE-540 |
| FE-06 | Token refresh and expiry handled | refresh before calls, 401 interceptor, no infinite retry | expired tokens reused or retry storms [LOW] | A07 · CWE-613 |
| FE-07 | No tokens or personal data in client logs / analytics | `console.log` of tokens or user data, analytics / session replay capturing form fields | [MEDIUM] | A09 · CWE-532 |
| FE-08 | Third-party scripts controlled | `<script src>` from CDNs without Subresource Integrity, tag managers loading arbitrary scripts | [LOW–MEDIUM] | A08 · CWE-829 |
| FE-09 | `postMessage` and cross-window communication validated | `message` listeners without an `event.origin` check; `postMessage(…, '*')` with sensitive data | [MEDIUM] | A01 · CWE-346 |
| FE-10 | Server-side rendering does not leak server data | SSR / server-component props, serialized page state, hydration payloads containing secrets or other users' data | [HIGH] | A01 · CWE-200 |

## HD — Transport, headers, CORS, CSRF, cookies

ASVS: *Secure Communication*, *Web Frontend Security*, *Session Management*.

| ID | Control | How | Bad | Ref |
|---|---|---|---|---|
| HD-01 | CORS strict | CORS configuration (Spring `CorsConfiguration`/`@CrossOrigin`, Express `cors()`, NestJS `enableCors`, Django `CORS_ALLOWED_ORIGINS`, ASP.NET `AddCors`, reverse-proxy headers) | reflected or `*` origin with credentials [HIGH]; `*` on an authenticated API [MEDIUM]; scattered per-route overrides [LOW] | A05 · CWE-942 |
| HD-02 | CSRF protection matches the session model | CSRF middleware / settings (`csrf().disable()`, `csrf-csrf`/`csurf`, Django `CsrfViewMiddleware`, `[ValidateAntiForgeryToken]`, `SameSite`) | disabled on a **cookie/session-authenticated** app [HIGH]; disabled on a pure bearer-token API = PASS (say so) | A01 · CWE-352 |
| HD-03 | Stateless where intended | session creation on bearer-token APIs | sessions created on APIs [LOW] | A04 · CWE-1004 |
| HD-04 | Security headers present | framework defaults not disabled (Spring `headers()`, `helmet`, Django `SecurityMiddleware`, ASP.NET header middleware), reverse-proxy headers: HSTS, CSP, `X-Content-Type-Options`, `frame-ancestors` / `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` | defaults disabled without reason [MEDIUM]; no CSP on the origin serving HTML [MEDIUM]; `unsafe-inline` / `unsafe-eval` scripts in CSP [LOW] | A05 · CWE-1021 · CWE-693 |
| HD-05 | Cookies hardened | `Secure`, `HttpOnly`, `SameSite`, `__Host-` prefix, domain scope of session and auth cookies | missing on session or token cookies [MEDIUM] | A05 · CWE-614 · CWE-1004 |
| HD-06 | TLS everywhere outside local | `http://` URLs and disabled TLS in non-local configuration (databases `sslmode`, brokers, object storage, inter-service calls, IdP); certificate verification disabled (`verify=False`, `rejectUnauthorized: false`, trust-all managers, `InsecureSkipVerify`) | plaintext or unverified TLS outside local [MEDIUM–HIGH] | A02 · CWE-319 · CWE-295 |
| HD-07 | Reverse proxy / gateway hardened | trusted-proxy settings (`forward-headers-strategy`, Express `trust proxy`, `ForwardedHeadersOptions`, nginx `real_ip_from`, Traefik/Envoy forwarded headers), proxy dashboards and admin APIs | client can forge `X-Forwarded-For`/`-Proto`/`-Host` trusted by the app (rate limits, logs, redirects, reset links) [MEDIUM]; proxy dashboard/admin API unauthenticated [HIGH]; header middleware not on every route [MEDIUM] | A05 · CWE-348 |
| HD-08 | HTTP methods and Host header controlled | `TRACE`, method-override headers, `Host` header used to build absolute URLs | host-header injection into links or emails [MEDIUM] | A05 · CWE-644 |

## CR — Cryptography & data protection

ASVS: *Cryptography*, *Data Protection*.

| ID | Control | How | Bad | Ref |
|---|---|---|---|---|
| CR-01 | Strong algorithms and modes | MD5/SHA-1 for security purposes, DES/3DES/RC4, AES-ECB, CBC without integrity, static IVs/nonces, RSA < 2048 bits, home-made crypto | broken or misused primitive protecting data or tokens [HIGH] | A02 · CWE-327 |
| CR-02 | Secure randomness for security values | tokens, ids, reset codes, nonces from `Math.random`, `java.util.Random`, Python `random`, `rand()` | predictable security value [HIGH] | A02 · CWE-338 |
| CR-03 | Keys managed outside the code | encryption/signing keys in source or config; rotation; KMS / HSM / secret-store use | key in the repository [CRITICAL for non-local]; no rotation path [LOW] | A02 · CWE-321 |
| CR-04 | Sensitive data encrypted at rest where required | database columns, files and backups holding credentials, government ids, financial or health data | stored in clear where policy or regulation requires encryption [MEDIUM–HIGH] | A02 · CWE-311 |
| CR-05 | Sensitive data minimized in responses and storage | API responses, exports, caches, analytics returning more personal data than needed | excessive data exposure [MEDIUM] | A01 · API3 · CWE-213 |
| CR-06 | No sensitive data in URLs or shared caches | ids, tokens, personal data in query strings; `Cache-Control` on authenticated responses | sensitive data cached by browsers/proxies or logged through URLs [MEDIUM] | A04 · CWE-598 · CWE-524 |

## SC — Secrets & configuration

ASVS: *Configuration*.

| ID | Control | How | Bad | Ref |
|---|---|---|---|---|
| SC-01 | No plaintext secrets in tracked files | grep `password|passwd|secret|apikey|api_key|token|private_key|BEGIN .*PRIVATE` over config, IaC, scripts, CI files, compose files (exclude build output and dependencies); `gitleaks detect` / `trufflehog` if installed | real secret for a non-local environment [CRITICAL]; obvious local-dev default [LOW, but list it] | A07 · CWE-798 |
| SC-02 | Encrypted secret stores really encrypted | Ansible Vault, SOPS, sealed-secrets, git-crypt: every such file has its encryption header; no decrypted copy tracked | plaintext "vault" or decrypted copy committed [CRITICAL] | A05 · CWE-312 |
| SC-03 | Git history clean | `git log -p --all -S'<pattern>'`, `gitleaks detect --log-opts=--all` | secret removed from HEAD but still in history → must be **rotated** [HIGH] | A07 · CWE-798 |
| SC-04 | Ignore rules cover secret files | `.gitignore` / `.dockerignore` cover `.env`, `*.pem`, `*.key`, `*.p12`, `*.jks`, local settings | [LOW]; secrets copied into images through a missing `.dockerignore` [HIGH] | A05 · CWE-538 |
| SC-05 | Production configuration hardened | debug flags (`DEBUG=True`, `NODE_ENV` ≠ `production`, `ASPNETCORE_ENVIRONMENT=Development`), verbose SQL logging, stack traces in responses, dev dependencies in the runtime image | any of these in production [MEDIUM] | A05 · CWE-489 |
| SC-06 | No default credentials on infrastructure | compose / Helm / IaC defaults for databases, brokers, caches, object storage and admin UIs (`postgres/postgres`, `guest/guest`, `minioadmin`, Redis without password) | default credentials outside local [CRITICAL] | A07 · CWE-1392 |
| SC-07 | Least-privilege service accounts | database user rights (owner? superuser?), migration user vs runtime user, broker permissions, bucket policies, cloud IAM roles of the app | runtime user is superuser / owns every schema [MEDIUM]; public bucket or wildcard IAM policy [CRITICAL] | A01 · CWE-250 |
| SC-08 | Environments separated | the same secrets, accounts or databases shared between test and production; test seed data applied to production | [MEDIUM–HIGH] | A05 · CWE-1188 |

## MQ — Messaging & service-to-service

ASVS: *API and Web Service*, *Authorization*. Kafka, RabbitMQ, JMS, SQS/SNS, Pub/Sub, NATS, gRPC, webhooks and internal HTTP between services. None in the stack → `N/A`.

| ID | Control | How | Bad | Ref |
|---|---|---|---|---|
| MQ-01 | Caller identity in messages is verifiable | how the producer puts identity into the message (signed token vs plain header/field) and how the consumer reads it | consumer trusts a plain header or field any broker client can set [CRITICAL] (see TK-08) | A07 · CWE-290 |
| MQ-02 | Broker / service-to-service access restricted | broker users, vhosts, ACLs, topic permissions; mTLS / network policies between services | any app can publish to another app's request queue/topic with a shared account [HIGH] | A01 · CWE-284 |
| MQ-03 | Message payloads deserialized safely | see IN-07 for message converters | — | A08 · CWE-502 |
| MQ-04 | Reply destinations not abusable | consumers honouring an arbitrary `replyTo` / callback URL | data sent to an attacker-chosen destination [MEDIUM] | A01 · CWE-441 |
| MQ-05 | Missing identity is refused | consumer branch when the identity token/header is absent; producer side when the caller has no identity | absent identity takes a "system" / unsecured code path instead of an error [HIGH] | A07 · CWE-306 |
| MQ-06 | Incoming webhooks verified | webhook handlers: signature / HMAC verification, timestamp / replay window | unsigned webhook triggers business actions [HIGH] | A08 · CWE-345 |
| MQ-07 | Third-party API responses treated as untrusted | data from external APIs used in queries, redirects, HTML or commands without validation | [MEDIUM–HIGH] | API10 · CWE-20 |

## DP — Dependencies, images, supply chain

ASVS: *Secure Coding and Architecture*.

| ID | Control | How | Bad | Ref |
|---|---|---|---|---|
| DP-01 | Back-end dependencies free of known vulnerabilities | `osv-scanner --lockfile=…` / `trivy fs` (any ecosystem), or the ecosystem tool: OWASP dependency-check (Maven/Gradle), `pip-audit`, `dotnet list package --vulnerable`, `govulncheck`, `bundle audit`, `composer audit`; read manifests for pinned old versions | HIGH/CRITICAL vulnerability in a reachable runtime library [HIGH] | A06 · CWE-1104 |
| DP-02 | Frontend / Node dependencies | `npm audit --omit=dev`, `yarn npm audit` / `yarn audit --groups dependencies`, `pnpm audit --prod` | HIGH/CRITICAL in runtime dependencies [HIGH]; dev-only [LOW] | A06 · CWE-1104 |
| DP-03 | Lockfiles committed and used | lockfile present; CI installs from it (`npm ci`, `--frozen-lockfile`, `pip install --require-hashes`, `go.sum`) | builds resolve versions at install time [LOW–MEDIUM] | A08 · CWE-494 |
| DP-04 | Container images hardened | Dockerfile `USER` non-root, base image pinned by tag/digest, minimal base, no secrets in `ENV` / `ARG` / layers | runs as root [MEDIUM]; `latest` tag [LOW]; secret baked into an image [CRITICAL] | A05 · CWE-250 |
| DP-05 | CI security gates | the pipeline runs dependency scan, secret scan, SAST (Semgrep, CodeQL, Sonar security rules) and image scan; failures block | none [MEDIUM] | A08 · CWE-1357 |
| DP-06 | CI credentials protected | secrets echoed, `set -x` near secrets, secrets in plain pipeline variables, untrusted PR builds with access to secrets, unpinned third-party CI actions | [HIGH] | A08 · CWE-532 |
| DP-07 | Dependency sources trusted | registry configuration (scoped internal packages, pinned registry), install scripts of new dependencies | internal package names resolvable from a public registry (dependency confusion) [HIGH] | A08 · CWE-427 |

## LG — Logging, monitoring, abuse & resource limits

ASVS: *Security Logging and Error Handling*.

| ID | Control | How | Bad | Ref |
|---|---|---|---|---|
| LG-01 | Security events logged | authentication failures, access denied, privilege and role changes, admin actions — with who / when / what | none [MEDIUM] | A09 · CWE-778 |
| LG-02 | No secrets or personal data in logs | logging of whole DTOs/entities (`toString`, `JSON.stringify(req.body)`), emails, ids, card numbers, tokens | [MEDIUM] | A09 · CWE-532 |
| LG-03 | Audit trail for sensitive business actions | who submitted / approved / changed permissions, with timestamps, in tamper-resistant storage | missing on actions that must be accountable [MEDIUM] | A09 · CWE-778 |
| LG-04 | Rate limiting and anti-automation | gateway or middleware rate limits (`express-rate-limit`, `@nestjs/throttler`, `django-ratelimit`, ASP.NET `RateLimiter`, Bucket4j, Resilience4j), CAPTCHA on abuse-prone flows | none on public or expensive endpoints [LOW–MEDIUM] | API4 · API6 · CWE-770 |
| LG-05 | Concurrency and double submission handled | unique constraints, optimistic locking / version columns, idempotency keys on payment-like operations | a race produces duplicate or inconsistent state [MEDIUM] | A04 · CWE-362 |
| LG-06 | Audit actor derived server-side | `createdBy`, owner, tenant written from request fields instead of the authenticated principal | client can record another user/tenant as the actor [MEDIUM]; permission check validates only the first of several ids while the query uses all [HIGH] | A01 · CWE-639 |
| LG-07 | Resource limits on requests | body size limits, timeouts, max multipart parts, decompression limits (zip bombs), pagination caps (see IN-14) | unbounded body or decompression [MEDIUM] | API4 · CWE-400 |

## TS — Security tests

ASVS: *Secure Coding and Architecture*. Uses the project's own test framework (JUnit + Spring Security Test / REST Assured, Jest/Vitest + Supertest, pytest + Django/DRF/FastAPI test clients, xUnit + `WebApplicationFactory`, Go `httptest`, RSpec request specs, PHPUnit/Pest).

| ID | Control | How | Bad | Ref |
|---|---|---|---|---|
| TS-01 | Security integration tests exist **per module** | tests asserting 401/403 or forbidden exceptions with real or mocked identities (`jwt()`, `@WithMockUser`, Supertest with/without token, `force_authenticate`, test auth handlers) | module with entry points and no security test [HIGH] | A01 · CWE-1059 |
| TS-02 | Coverage = every entry point | entry points in the AZ-02 inventory vs entry points hit by a 401/403 test. Ideal: **one test that enumerates the framework's route table** (Spring `RequestMappingHandlerMapping`, Express router stack, NestJS `DiscoveryService`, Django `get_resolver()`, FastAPI `app.routes`, ASP.NET `EndpointDataSource`, Rails routes) and asserts anonymous calls are refused, so new endpoints are covered automatically | partial coverage [MEDIUM]; list the uncovered rows | A01 · CWE-1059 |
| TS-03 | IDOR tests | tests calling with tenant A's identity on tenant B's object, expecting 403/404 | none for the AZ-03 rows [HIGH] | A01 · API1 · CWE-639 |
| TS-04 | Role matrix tests | each sensitive endpoint × role (allowed / denied) | [MEDIUM] | A01 · API5 · CWE-285 |
| TS-05 | Authorization policy unit tests include unknown / null cases | tests of the permission evaluator / policy / guard assert deny for an unknown type, unknown action, null target and exception paths | none [HIGH] (fail-closed unverified) | A01 · CWE-280 |
| TS-06 | Security tests run in CI with security on | not skipped/disabled, not excluded by the build configuration, run in the pipeline; the test setup does not disable authentication (permit-all test config, `addFilters = false`, auth middleware mocked away globally) | tests exist but security is turned off while they run [HIGH] | A05 · CWE-1059 |

## AR — Architecture guard rules

ASVS: *Secure Coding and Architecture*. Automated rules that stop a new endpoint from shipping without authorization: ArchUnit (Java/Kotlin), ArchUnitTS / dependency-cruiser / custom ESLint rules (TypeScript), import-linter / pytest-archon or a pytest over the route table (Python), NetArchTest / ArchUnitNET (.NET), a route-table test or custom analyzer (Go), Semgrep rules (any language).

| ID | Control | How | Bad | Ref |
|---|---|---|---|---|
| AR-01 | A security guard rule exists and runs per module | the tool's dependency + its rules/tests, not disabled | absent [HIGH] — the only automated guard that a new endpoint cannot ship without an authorization rule | A04 · CWE-1059 |
| AR-02 | Rule: every HTTP handler has an authorization rule | rule over controllers / routes | missing [HIGH] | A01 · CWE-862 |
| AR-03 | Rule: every non-HTTP handler has an authorization rule | rule over consumers / listeners / resolvers | missing [HIGH] | A01 · CWE-862 |
| AR-04 | Rule: customer-reachable handlers with id parameters use an object-level check | custom rule reading the authorization expression / decorator | missing [MEDIUM] | A01 · CWE-639 |
| AR-05 | Rule: layering — handlers do not reach persistence directly | layered-architecture rule | missing [LOW] | A04 · CWE-1061 |
| AR-06 | Rule: forbidden APIs | no shell execution, unsafe deserialization, `eval`, raw-SQL helpers, `System.out` / `console.log` in production code | missing [LOW] | A04 · CWE-676 |
| AR-07 | Frozen / baselined violations reviewed | ArchUnit `FreezingArchRule` store, ESLint / Semgrep baseline files | a large frozen backlog hiding real violations [MEDIUM] | A04 · CWE-1059 |

---

## Stack guide

Where each concept lives, per stack. Use it to apply the controls above to whatever Phase 3 discovered. For a stack not listed, find the same concepts (route table, auth middleware, authorization primitive, token validation, test client) and record in `surface.md` where they are.

### Back end

| Stack | Entry points | Authentication setup | Authorization primitive | Token validation | Test client / route table |
|---|---|---|---|---|---|
| **Spring Boot / Spring Security** (Java, Kotlin) | `@RestController` + `@*Mapping`, `@*Listener`, `@MessageMapping`, `@QueryMapping` | `SecurityFilterChain` beans, `@Order`, `securityMatcher` | `@PreAuthorize` / `@Secured` / `@RolesAllowed` + `@EnableMethodSecurity`, `PermissionEvaluator`, `AuthorizationManager` | `spring.security.oauth2.resourceserver.jwt.*`, `JwtDecoder`, `JwtAuthenticationConverter` | MockMvc / WebTestClient + `spring-security-test` (`jwt()`, `@WithMockUser`); `RequestMappingHandlerMapping` |
| **Quarkus / Jakarta EE / Micronaut** | JAX-RS `@Path` + `@GET…`, `@Controller`, messaging `@Incoming` | `quarkus.http.auth.*`, `micronaut.security.*`, `web.xml` constraints | `@RolesAllowed`, `@Authenticated`, `@PermitAll`, `@Secured`, `SecurityIdentity` checks | `mp.jwt.verify.*`, `quarkus.oidc.*`, `micronaut.security.token.jwt.*` | `@QuarkusTest` + `@TestSecurity`, REST Assured; Micronaut `HttpClient` |
| **Express / Fastify / Koa** (Node) | `app.get/post…`, `router.*`, `fastify.route` | global middleware order (`app.use(auth)`), Passport strategies, `express-jwt`, `@fastify/jwt` | middleware per route/router, CASL, custom `requireRole` | `jsonwebtoken.verify` (`algorithms`, `audience`, `issuer`), `jose.jwtVerify`, `express-jwt` options | Supertest; router stack / `fastify.printRoutes()` |
| **NestJS** | `@Controller` + `@Get…`, `@MessagePattern`, `@SubscribeMessage`, `@Resolver` | global guard (`APP_GUARD`), `@UseGuards`, `@Public()` metadata | guards, `@Roles()` + `RolesGuard`, CASL policies | `@nestjs/jwt`, `passport-jwt` (`ignoreExpiration`, `algorithms`) | `@nestjs/testing` + Supertest; `DiscoveryService` |
| **Next.js / Nuxt / Remix / SvelteKit** (server side) | `app/**/route.ts`, `pages/api/**`, server actions, `server/api/**`, loaders/actions, `+server.ts` | `middleware.ts`, Auth.js, Nuxt server middleware, `hooks.server.ts` | checks inside route handlers and server actions (every server action is a public endpoint) | Auth.js session / JWT config, `jose` | route-handler unit tests, Playwright |
| **Django / DRF** | `urls.py` `path()`, views, ViewSets, `@action` | `AUTHENTICATION_BACKENDS`, DRF `DEFAULT_AUTHENTICATION_CLASSES`, middleware | `@login_required`, `permission_required`, DRF `permission_classes` + `DEFAULT_PERMISSION_CLASSES`, `get_queryset` scoping, django-guardian | `rest_framework_simplejwt` settings, PyJWT / Authlib | `APIClient` (`force_authenticate`); `get_resolver()` |
| **Flask / FastAPI** | `@app.route`, blueprints; `@router.get…`, `APIRouter` | `before_request`, Flask-Login / Flask-JWT-Extended; FastAPI `dependencies=[Depends(...)]` on app/router | decorators, `Depends(require_role)`, `Security(scopes=…)` | `jwt.decode(..., algorithms=[...], audience=...)`, Authlib, python-jose | Flask test client; FastAPI `TestClient`, `app.routes` |
| **ASP.NET Core** | controllers `[Http*]` / `[Route]`, minimal APIs `Map*`, SignalR hubs, gRPC services | `AddAuthentication`, middleware order (`UseAuthentication` before `UseAuthorization`), `FallbackPolicy` | `[Authorize(Roles/Policy)]`, `[AllowAnonymous]`, `IAuthorizationHandler`, resource-based `IAuthorizationService` | `AddJwtBearer` → `TokenValidationParameters` (`ValidateIssuer/Audience/Lifetime/IssuerSigningKey`, `ClockSkew`) | `WebApplicationFactory` + test auth handler; `EndpointDataSource` |
| **Go** (net/http, Gin, Echo, Fiber, chi) | `HandleFunc`, `r.GET…`, route groups | middleware on the router/group (`r.Use`) | middleware or checks in handlers, Casbin / OPA | `golang-jwt` `Parse` with a keyfunc checking `alg`, `WithAudience` / `WithIssuer`, `go-oidc` verifier | `httptest`; route listing (`gin.Routes()`, `chi.Walk`) |
| **Ruby on Rails** | `config/routes.rb`, controllers | `before_action :authenticate_user!` (Devise), `skip_before_action` | Pundit `authorize` / `policy_scope`, CanCanCan, `verify_authorized` | `devise-jwt`, `jwt` gem verify options | request specs; `Rails.application.routes.routes` |
| **PHP — Laravel / Symfony** | `routes/*.php`, controllers; `#[Route]` | `auth` / `auth:sanctum` middleware groups; Symfony `security.yaml` firewalls | Gates / Policies, `$this->authorize`, `can:` middleware; Voters, `#[IsGranted]` | Sanctum / Passport, `lexik/jwt-authentication-bundle` | feature tests (`actingAs`); `php artisan route:list`, `bin/console debug:router` |

### Front end

| Stack | Unsafe sinks (FE-01) | Token handling (FE-02/03) | Build-time env and source maps (FE-04/05) |
|---|---|---|---|
| **React** (Vite, Next.js, CRA) | `dangerouslySetInnerHTML`, `href={userValue}`, refs writing `innerHTML` | OIDC library storage, `axios`/`fetch` interceptors | `VITE_*`, `NEXT_PUBLIC_*`, `REACT_APP_*`; `build.sourcemap`, `productionBrowserSourceMaps`, `GENERATE_SOURCEMAP` |
| **Angular** | `bypassSecurityTrustHtml/Url/ResourceUrl/Script/Style`, `[innerHTML]`, `ElementRef.nativeElement.innerHTML` | `angular-oauth2-oidc` / MSAL storage, `HttpInterceptor` | `environment*.ts`, `NG_APP_*`; `angular.json` `sourceMap` |
| **Vue / Nuxt** | `v-html`, render functions writing `innerHTML` | persisted Pinia/Vuex state holding tokens | `VITE_*`, `NUXT_PUBLIC_*`; `build.sourcemap` |
| **Svelte / SvelteKit** | `{@html}` | stores persisted to web storage | `PUBLIC_*` env; `build.sourcemap` |
| **Server templates** | Thymeleaf `th:utext`, FreeMarker `?no_esc`, Jinja2 `|safe` / `autoescape false`, ERB `raw` / `html_safe`, Blade `{!! !!}`, Razor `Html.Raw`, EJS `<%-` | session cookies | — |
