from django.urls import path
from .views import IntegrationDetailView, IntegrationListCreateView, MyIntegrationsView

urlpatterns = [
    path("api/integrations/me/", MyIntegrationsView.as_view()),
    path("api/integrations/", IntegrationListCreateView.as_view()),
    path("api/integrations/<int:pk>/", IntegrationDetailView.as_view()),
]
