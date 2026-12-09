from rest_framework import generics
from rest_framework.exceptions import PermissionDenied

from .models import UserProfile
from .serializers import UserProfileSerializer


def current_profile(request):
    claims = request.user
    profile, _ = UserProfile.objects.get_or_create(
        user_id=claims["sub"],
        defaults={
            "email": claims.get("email", ""),
            "first_name": claims.get("first_name", ""),
            "last_name": claims.get("last_name", ""),
        },
    )
    return profile


class MyProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer

    def get_object(self):
        return current_profile(self.request)


class UserListView(generics.ListAPIView):
    serializer_class = UserProfileSerializer

    def get_queryset(self):
        if "users:list" not in self.request.user.get("permissions", []):
            raise PermissionDenied("Administrator role required.")
        return UserProfile.objects.all().order_by("user_id")
