from rest_framework.test import APITestCase

from .models import Order


class ClaimsUser(dict):
    @property
    def is_authenticated(self):
        return True


class OrderIsolationTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(user=ClaimsUser(sub="alice"))

    def test_create_uses_authenticated_user_and_list_is_scoped(self):
        response = self.client.post(
            "/api/orders/",
            {"total": "18.25", "user_id": "mallory", "status": "completed"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["user_id"], "alice")
        self.assertEqual(response.data["status"], "pending")

        Order.objects.create(user_id="bob", total="50.00")
        response = self.client.get("/api/orders/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["user_id"] for item in response.data], ["alice"])

    def test_detail_cannot_read_another_users_order(self):
        order = Order.objects.create(user_id="bob", total="50.00")
        response = self.client.get(f"/api/orders/{order.pk}/")
        self.assertEqual(response.status_code, 404)
