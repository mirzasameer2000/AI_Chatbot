from django.test import TestCase
from rest_framework.test import APIClient
from django.conf import settings

class IngestTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.credentials(HTTP_X_API_KEY=settings.INGEST_API_KEY or "test-key")

    def test_ingest_minimal(self):
        resp = self.client.post("/api/tickets/ingest/", {"message": "forgot password"}, format="json")
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertIn("ticket", data)
        self.assertTrue(data["auto_reply"])
