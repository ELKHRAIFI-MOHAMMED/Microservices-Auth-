# Transit: a microservices API gateway demo

Transit is a small educational stack showing how an API gateway routes requests
to independent Django REST services. It keeps each service's database separate,
uses Docker DNS rather than container IPs, and lets each backend validate the
same signed access token independently.

## Architecture

```mermaid
flowchart LR
    Browser[React + TypeScript frontend] -->|same-origin HTTP| Gateway[Nginx API gateway]
    Gateway -->|/api/auth/*| Auth[Auth service]
    Gateway -->|/api/users/*| Users[User service]
    Gateway -->|/api/integrations/*| Integrations[Integration service]
    Gateway -->|/api/orders/*| Orders[Order service]
    Users -->|JWKS public key| Auth
    Integrations -->|JWKS public key| Auth
    Orders -->|JWKS public key| Auth
    Auth --> AuthDB[(Auth SQLite)]
    Users --> UsersDB[(User SQLite)]
    Integrations --> IntegrationsDB[(Integration SQLite)]
    Orders --> OrdersDB[(Order SQLite)]
```

```text
microservices-gateway/
├── docker-compose.yml
├── .env.example
├── nginx/
│   └── nginx.conf
├── frontend/
│   ├── src/
│   └── Dockerfile
├── services/
│   ├── requirements.txt
│   ├── auth-service/
│   ├── user-service/
│   ├── integration-service/
│   └── order-service/
└── shared/
    └── authentication/
        ├── jwt_validator.py
        └── README.md
```

## Concepts in this project

- **Microservice:** a small independently configured application that owns a
  focused capability and its data. Here, accounts, profiles, integrations, and
  orders run as four Django services, each with its own SQLite database.
- **API Gateway:** the single public entry point that routes client requests to
  the appropriate backend. The browser does not call backend containers
  directly.
- **Reverse proxy:** Nginx accepts a client request and forwards it to an
  upstream service, returning that service's response to the client.
- **Docker service discovery:** Compose puts containers on a private network
  and makes each service reachable by its Compose service name, such as
  `auth-service:8000`. Nginx uses Docker's internal DNS resolver and refreshes
  upstream addresses periodically, so replacement containers are discovered
  without hardcoded container IPs or a gateway rebuild.

## Routing

Nginx routes the following paths without stripping their prefixes:

| Gateway path | Docker upstream |
| --- | --- |
| `/api/auth/*` and `/.well-known/*` | `auth-service:8000` |
| `/api/users/*` | `user-service:8000` |
| `/api/integrations/*` | `integration-service:8000` |
| `/api/orders/*` | `order-service:8000` |
| Other `/api/*` paths | JSON 404 |
| `/` and frontend routes | `frontend:80` |

It forwards cookies and standard proxy headers, applies request timeouts, and
limits requests under `/api/auth/`. Nginx does not inspect or validate JWTs.
Only Nginx publishes a host port (`8080` by default); backend ports and the
frontend container port are private to the Compose network.

## Authentication and request flow

```mermaid
sequenceDiagram
    participant B as Browser
    participant N as Nginx
    participant A as Auth service
    participant S as A protected service
    B->>N: GET /api/auth/csrf/
    N->>A: Forward request
    A-->>B: CSRF cookie + token
    B->>N: POST /api/auth/login/ + X-CSRFToken
    N->>A: Forward credentials
    A->>A: Check password, issue RS256 access + refresh
    A-->>B: HTTP-only token cookies
    B->>N: GET /api/integrations/ + cookies
    N->>S: Forward cookies
    S->>A: Fetch public JWKS (cached)
    S->>S: Verify signature, RS256, issuer, audience, expiry
    S-->>B: Only this user's integrations
```

Auth Service is the only service with the RSA private key. It creates RS256
tokens using SimpleJWT and publishes only the public key in
`/.well-known/jwks.json`. Each backend uses the shared verifier to validate
the signature, algorithm, issuer, `microservices` audience, subject, and
expiration; identity, role, and permissions are read from signed claims, never from a
request's `user_id` or client-supplied identity headers. The public JWKS is
cached in each process for five minutes.

RSA lets Auth sign with a private key while downstream services need only the
public key to verify. Those services cannot issue valid tokens. The access
token and refresh token are HTTP-only cookies, so frontend JavaScript cannot
read their values. Browser cookies are automatically sent to the same-origin
gateway.

Cookies use `SameSite=Lax`; `COOKIE_SECURE=0` is the local HTTP default. Set
`COOKIE_SECURE=1` when serving the gateway over HTTPS. The frontend first
fetches `/api/auth/csrf/` and sends the readable CSRF cookie in
`X-CSRFToken` on unsafe requests. Auth endpoints and cookie-authenticated
backend writes enforce CSRF checks. Logout clears the browser cookies and
blacklists the refresh token. Already-issued access tokens remain usable until
their short expiration (15 minutes by default); this demo does not maintain an
access-token revocation list.

## Services and endpoints

| Service | Endpoints |
| --- | --- |
| Auth | `POST /api/auth/register/`, `POST /api/auth/login/`, `POST /api/auth/logout/`, `GET /api/auth/me/`, `POST /api/auth/refresh/`, `GET /api/auth/csrf/`, `GET /.well-known/jwks.json` |
| Users | `GET` and `PUT /api/users/me/`, `GET /api/users/` (admin role) |
| Integrations | `GET /api/integrations/me/`, `GET` and `POST /api/integrations/`, `GET` and `DELETE /api/integrations/{id}/` |
| Orders | `GET /api/orders/me/`, `GET` and `POST /api/orders/`, `GET /api/orders/{id}/` |

Integrations and orders are always filtered by the signed-in subject. Their
create endpoints ignore client-supplied owner IDs and statuses. The profile
service creates a local profile record when that user first requests their own
profile; its admin listing contains profiles observed by that service.

## Run locally

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Open [http://localhost:8080](http://localhost:8080). Register an account and
sign in. Auth, profile, integration, and order SQLite files are persisted in
separate Docker volumes. Compose starts each service's migrations before its
Django development server and checks health before starting Nginx.

To create an administrator for `/api/users/`, run:

```powershell
docker compose exec auth-service python manage.py createsuperuser
```

The custom user manager assigns the `admin` role to a superuser. Log in using
that account, then open its own profile once to create a profile row in the
User Service.

## Configuration and key storage

Copy `.env.example` to `.env` and set a long random `DJANGO_SECRET_KEY` before
sharing or deploying the demo. `COOKIE_SECURE` must be enabled behind HTTPS.
The RSA key is generated on Auth Service's first start and persisted in the
private `auth-keys` volume. No other container mounts that volume. To rotate
the signing key in this demo, stop the stack and coordinate a new JWKS/key
deployment; deleting `auth-keys` invalidates existing tokens and should only be
done intentionally.

This is a local learning setup, not a production deployment: it uses Django's
development server, SQLite, no TLS terminator, and a single signing key. Use a
production WSGI server, durable production databases, HTTPS, secret management,
logging/monitoring, and a planned key rotation procedure for real workloads.

## Add a microservice

1. Create a new independent Django project under `services/` with its own app,
   SQLite volume, Dockerfile, and health endpoint.
2. Add the service to `docker-compose.yml` on the `gateway` network. Give it
   `JWKS_URL=http://auth-service:8000/.well-known/jwks.json`; do not publish a
   host port or assign an IP.
3. Use `CookieJWTAuthentication` from `shared/authentication` and make all
   owner-scoped querysets filter by the verified `request.user["sub"]`.
4. Add a named upstream and an explicit `/api/<service>/*` route to Nginx.
   Preserve cookies and the forwarded headers.
5. Add the service to the gateway dependency/health checks and document its
   endpoints.

## Checks

Focused ownership-isolation tests are in the integration and order apps and
run with each service's Django test runner. For example:

```powershell
docker compose exec integration-service python manage.py test
docker compose exec order-service python manage.py test
```

With the stack running, smoke-test the gateway and protected endpoints:

```powershell
curl.exe -i http://localhost:8080/health
curl.exe -i http://localhost:8080/api/auth/csrf/
curl.exe -i http://localhost:8080/api/auth/me/
```

The last request should be unauthorized without a valid access cookie. Backend
containers have no host-published ports, so only Nginx is reachable from the
host. The API Explorer in the frontend exercises authenticated GET, POST, PUT,
and DELETE calls and displays status, response time, and JSON output.
