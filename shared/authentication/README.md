# Shared authentication

Downstream services use `CookieJWTAuthentication` to read the HTTP-only
`access_token` cookie and independently validate its RS256 signature against
Auth Service's JWKS endpoint. Validation requires the configured issuer,
`microservices` audience, subject, issue time, and expiration.

The JWKS is cached in-process for five minutes. The private key is never read
or mounted by a downstream service. Unsafe cookie-authenticated requests also
use Django REST Framework's CSRF enforcement.
