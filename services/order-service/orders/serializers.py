from rest_framework import serializers
from .models import Order


class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ("id", "user_id", "reference", "status", "total", "created_at")
        read_only_fields = ("id", "user_id", "reference", "status", "created_at")

    def create(self, validated_data):
        return Order.objects.create(user_id=self.context["request"].user["sub"], **validated_data)
