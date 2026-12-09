from rest_framework import serializers
from .models import Integration


class IntegrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Integration
        fields = ("id", "user_id", "name", "provider", "status", "created_at")
        read_only_fields = ("id", "user_id", "status", "created_at")

    def create(self, validated_data):
        return Integration.objects.create(
            user_id=self.context["request"].user["sub"], **validated_data
        )
