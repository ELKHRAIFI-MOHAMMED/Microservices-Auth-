from datetime import datetime, timedelta, timezone
import os
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from django.test import SimpleTestCase
from rest_framework.exceptions import AuthenticationFailed

from authentication.jwt_validator import validate_access_token


class JWTValidationTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.public_key = cls.private_key.public_key()

    def make_token(self, **overrides):
        now = datetime.now(timezone.utc)
        claims = {
            "sub": "42",
            "iss": "test-issuer",
            "aud": "microservices",
            "iat": now,
            "exp": now + timedelta(minutes=5),
            "token_type": "access",
            "role": "user",
            "permissions": [],
        }
        claims.update(overrides)
        return jwt.encode(
            claims,
            self.private_key,
            algorithm="RS256",
            headers={"kid": "test-key"},
        )

    def validate(self, token):
        with patch.dict(os.environ, {"JWT_ISSUER": "test-issuer"}):
            with patch(
                "authentication.jwt_validator._get_public_key",
                return_value=self.public_key,
            ):
                return validate_access_token(token)

    def test_accepts_valid_access_token(self):
        self.assertEqual(self.validate(self.make_token())["sub"], "42")

    def test_rejects_expired_token(self):
        expired = datetime.now(timezone.utc) - timedelta(minutes=1)
        with self.assertRaises(AuthenticationFailed):
            self.validate(self.make_token(exp=expired))

    def test_rejects_wrong_audience_and_non_access_tokens(self):
        with self.assertRaises(AuthenticationFailed):
            self.validate(self.make_token(aud="auth-service"))
        with self.assertRaises(AuthenticationFailed):
            self.validate(self.make_token(token_type="refresh"))

    def test_rejects_non_rs256_algorithm(self):
        token = jwt.encode(
            {"sub": "42", "iss": "test-issuer", "aud": "microservices"},
            "not-a-private-key",
            algorithm="HS256",
        )
        with self.assertRaises(AuthenticationFailed):
            self.validate(token)
