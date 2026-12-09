from rest_framework import serializers
from .models import UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = ("user_id", "email", "first_name", "last_name", "created_at")
        read_only_fields = ("user_id", "email", "created_at")
