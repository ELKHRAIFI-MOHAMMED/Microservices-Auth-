from django.urls import path
from .views import (
    LoginView,
    LogoutView,
    MeView,
    RefreshView,
    RegisterView,
    csrf_cookie,
    jwks,
)

urlpatterns = [
    path("api/auth/csrf/", csrf_cookie),
    path("api/auth/register/", RegisterView.as_view()),
    path("api/auth/login/", LoginView.as_view()),
    path("api/auth/logout/", LogoutView.as_view()),
    path("api/auth/me/", MeView.as_view()),
    path("api/auth/refresh/", RefreshView.as_view()),
    path(".well-known/jwks.json", jwks),
]
