import base64
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from django.conf import settings
from django.contrib.auth import authenticate
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .serializers import RegistrationSerializer, UserSerializer
from .tokens import KEY_ID, create_token_pair, decode_refresh_token


def _set_auth_cookies(response, access, refresh):
    common = {
        "httponly": True,
        "secure": settings.COOKIE_SECURE,
        "samesite": "Lax",
        "path": "/",
    }
    response.set_cookie("access_token", access, max_age=settings.ACCESS_TOKEN_MINUTES * 60, **common)
    response.set_cookie("refresh_token", refresh, max_age=settings.REFRESH_TOKEN_DAYS * 86400, **common)
    return response


def _clear_auth_cookies(response):
    response.delete_cookie("access_token", path="/", samesite="Lax")
    response.delete_cookie("refresh_token", path="/", samesite="Lax")
    return response


@ensure_csrf_cookie
def csrf_cookie(request):
    return JsonResponse({"csrfToken": get_token(request)})


def jwks(request):
    public_key = serialization.load_pem_private_key(
        Path(settings.JWT_PRIVATE_KEY_PATH).read_bytes(), password=None
    ).public_key().public_numbers()

    def encode_number(value):
        raw = value.to_bytes((value.bit_length() + 7) // 8, "big")
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

    return JsonResponse(
        {
            "keys": [
                {
                    "kty": "RSA",
                    "use": "sig",
                    "alg": "RS256",
                    "kid": KEY_ID,
                    "n": encode_number(public_key.n),
                    "e": encode_number(public_key.e),
                }
            ]
        }
    )


@method_decorator(csrf_protect, name="dispatch")
class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        email = request.data.get("email", "")
        password = request.data.get("password", "")
        user = authenticate(request, username=email, password=password)
        if not user or not user.is_active:
            return Response({"detail": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED)
        response = Response(UserSerializer(user).data)
        access, refresh = create_token_pair(user)
        return _set_auth_cookies(response, access, refresh)


@method_decorator(csrf_protect, name="dispatch")
class LogoutView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        refresh_token = request.COOKIES.get("refresh_token")
        if refresh_token:
            try:
                decode_refresh_token(refresh_token).blacklist()
            except (TokenError, User.DoesNotExist):
                pass
        return _clear_auth_cookies(Response({"detail": "Logged out."}))


class MeView(APIView):
    def get(self, request):
        user_id = request.user.get("sub")
        try:
            user = User.objects.get(pk=user_id, is_active=True)
        except User.DoesNotExist:
            return Response({"detail": "User no longer exists."}, status=status.HTTP_401_UNAUTHORIZED)
        return Response(UserSerializer(user).data)


@method_decorator(csrf_protect, name="dispatch")
class RefreshView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        token = request.COOKIES.get("refresh_token")
        if not token:
            return Response({"detail": "Refresh token is required."}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            refresh = decode_refresh_token(token)
            user = User.objects.get(pk=refresh["sub"], is_active=True)
            refresh.blacklist()
        except (TokenError, User.DoesNotExist, KeyError):
            return Response({"detail": "Invalid or expired refresh token."}, status=status.HTTP_401_UNAUTHORIZED)
        response = Response({"detail": "Tokens refreshed."})
        access, refresh = create_token_pair(user)
        return _set_auth_cookies(response, access, refresh)
