from rest_framework import generics

from .models import Integration
from .serializers import IntegrationSerializer


class IntegrationListCreateView(generics.ListCreateAPIView):
    serializer_class = IntegrationSerializer

    def get_queryset(self):
        return Integration.objects.filter(user_id=self.request.user["sub"])


class MyIntegrationsView(IntegrationListCreateView):
    pass


class IntegrationDetailView(generics.RetrieveDestroyAPIView):
    serializer_class = IntegrationSerializer

    def get_queryset(self):
        return Integration.objects.filter(user_id=self.request.user["sub"])
