from rest_framework.test import APITestCase

from .models import Integration


class ClaimsUser(dict):
    @property
    def is_authenticated(self):
        return True


class IntegrationIsolationTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(user=ClaimsUser(sub="alice"))

    def test_create_uses_authenticated_user_and_list_is_scoped(self):
        response = self.client.post(
            "/api/integrations/",
            {"name": "GitHub", "provider": "github", "user_id": "mallory"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["user_id"], "alice")

        Integration.objects.create(user_id="bob", name="Other", provider="example")
        response = self.client.get("/api/integrations/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["user_id"] for item in response.data], ["alice"])

    def test_detail_cannot_read_or_delete_another_users_integration(self):
        integration = Integration.objects.create(
            user_id="bob", name="Private", provider="example"
        )
        response = self.client.get(f"/api/integrations/{integration.pk}/")
        self.assertEqual(response.status_code, 404)
        response = self.client.delete(f"/api/integrations/{integration.pk}/")
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Integration.objects.filter(pk=integration.pk).exists())
