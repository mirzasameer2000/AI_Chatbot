from django.test import override_settings
from rest_framework.test import APITestCase

@override_settings(LLM_ENABLED=False, INGEST_API_KEY='test-key')
@override_settings(REST_FRAMEWORK={"DEFAULT_THROTTLE_RATES": {"ingest": "1000/min"}})
class IngestWithoutLLMTests(APITestCase):
    def test_ingest_creates_ticket_without_llm_auto_reply(self):
        payload = {
            "provider": "openai",          # provider value won’t matter, LLM disabled
            "email": "user@example.com",
            "subject": "Odd edge case",
            "message": "This is a very generic message that should not hit a prefilter solution."
        }
        # header name must match view's API key check (X-API-Key)
        res = self.client.post("/api/tickets/ingest/", payload, format="json",
                               HTTP_X_API_KEY="test-key")
        self.assertEqual(res.status_code, 201, res.content)
        data = res.json()
        # When LLM is disabled and prefilter misses, we still create a ticket,
        # but no automated reply should be present.
        self.assertIn("ticket", data)
        self.assertFalse(data.get("auto_reply", False))
