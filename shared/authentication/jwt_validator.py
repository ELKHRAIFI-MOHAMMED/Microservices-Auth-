import time
import base64
import os
from typing import Any
from threading import Lock

import jwt
import requests
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicNumbers
from rest_framework.authentication import BaseAuthentication, SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed

_cache: dict[str, Any] = {"keys": {}, "expires": 0.0}
_cache_lock = Lock()


class AuthenticatedClaims(dict):
    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False


def _decode_uint(value: str) -> int:
    return int.from_bytes(base64.urlsafe_b64decode(value + "=" * (-len(value) % 4)), "big")


def _get_public_key(kid: str):
    with _cache_lock:
        if time.monotonic() >= _cache["expires"]:
            response = requests.get(os.environ["JWKS_URL"], timeout=3)
            response.raise_for_status()
            keys = response.json().get("keys", [])
            _cache["keys"] = {
                item["kid"]: RSAPublicNumbers(
                    _decode_uint(item["e"]), _decode_uint(item["n"])
                ).public_key()
                for item in keys
                if item.get("kty") == "RSA" and item.get("alg") == "RS256"
            }
            _cache["expires"] = time.monotonic() + 300
        key = _cache["keys"].get(kid)
        if not kid and len(_cache["keys"]) == 1:
            key = next(iter(_cache["keys"].values()))
        if key is None:
            raise AuthenticationFailed("Unknown token signing key.")
        return key


def validate_access_token(token: str) -> dict[str, Any]:
    try:
        header = jwt.get_unverified_header(token)
        if header.get("alg") != "RS256":
            raise AuthenticationFailed("Unsupported token signing algorithm.")
        claims = jwt.decode(
            token,
            _get_public_key(header.get("kid", "")),
            algorithms=["RS256"],
            issuer=os.environ.get("JWT_ISSUER", "microservices-auth"),
            audience="microservices",
            options={"require": ["exp", "iat", "sub", "iss", "aud"]},
        )
        if claims.get("token_type") != "access":
            raise AuthenticationFailed("Access token required.")
        if not isinstance(claims.get("role"), str) or not isinstance(
            claims.get("permissions"), list
        ):
            raise AuthenticationFailed("Token authorization claims are invalid.")
        return claims
    except AuthenticationFailed:
        raise
    except (jwt.PyJWTError, requests.RequestException, ValueError, KeyError) as exc:
        raise AuthenticationFailed("Invalid or expired access token.") from exc


class CookieJWTAuthentication(BaseAuthentication):
    cookie_name = "access_token"

    def authenticate(self, request):
        token = request.COOKIES.get(self.cookie_name)
        if not token:
            return None
        claims = validate_access_token(token)
        if request.method not in ("GET", "HEAD", "OPTIONS", "TRACE"):
            SessionAuthentication().enforce_csrf(request)
        return AuthenticatedClaims(claims), claims

    def authenticate_header(self, request):
        return "Cookie"
