"""HTTP API tests using mocked agent services (no model or audio downloads)."""

import io
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.cargo import CargoRequest, SupportedLanguage
from app.schemas.order_draft import OrderDraft
from app.services.order_completion import OrderCompletionResult
from app.services.voice_agent import VoiceAgentResult
from app.services.voice_transcriber import VoiceTranscription


class TestAgentAPI(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    @staticmethod
    def completion_result(draft=None, *, missing=None, ready=False, question=None, language="en"):
        return OrderCompletionResult(
            updated_order_draft=draft or OrderDraft(),
            missing_fields=missing or [],
            validation_errors=[],
            is_ready=ready,
            next_question=question,
            detected_language=language,
        )

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_cors_allows_both_local_frontend_origins(self):
        for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
            with self.subTest(origin=origin):
                response = self.client.get("/health", headers={"Origin": origin})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers.get("access-control-allow-origin"), origin)
                self.assertNotIn("access-control-allow-credentials", response.headers)

    def test_cors_preflight_allows_post_authorization_and_content_type(self):
        response = self.client.options(
            "/api/v1/ai/order-completion",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers.get("access-control-allow-origin"),
            "http://localhost:5173",
        )
        self.assertIn("POST", response.headers.get("access-control-allow-methods", ""))
        allowed_headers = response.headers.get("access-control-allow-headers", "").lower()
        self.assertIn("authorization", allowed_headers)
        self.assertIn("content-type", allowed_headers)
        self.assertNotIn("access-control-allow-credentials", response.headers)

    def test_cors_rejects_non_allowlisted_origin(self):
        response = self.client.get("/health", headers={"Origin": "http://evil.example"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("access-control-allow-origin", response.headers)

    @patch("app.main.run_cargo_agent")
    def test_complete_english_text_request(self, run_agent):
        request = CargoRequest(
            pickup_location="Dambulla",
            dropoff_location="Colombo",
            cargo_description="20 boxes of mangoes",
            detected_language=SupportedLanguage.ENGLISH,
        )
        run_agent.return_value = {
            "cargo_request": request,
            "detected_language": SupportedLanguage.ENGLISH,
            "missing_fields": [],
            "is_complete": True,
            "next_action": "ready",
            "error": None,
        }

        response = self.client.post(
            "/api/v1/ai/text-request",
            json={"text": "Move 20 boxes of mangoes from Dambulla to Colombo"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["is_complete"])
        self.assertEqual(body["next_action"], "ready")
        self.assertEqual(body["detected_language"], "en")
        self.assertEqual(body["cargo_request"]["dropoff_location"], "Colombo")

    @patch("app.main.run_cargo_agent")
    def test_incomplete_tamil_text_request(self, run_agent):
        request = CargoRequest(
            cargo_description="காய்கறிகள்",
            detected_language=SupportedLanguage.TAMIL,
        )
        run_agent.return_value = {
            "cargo_request": request,
            "detected_language": SupportedLanguage.TAMIL,
            "missing_fields": ["pickup_location", "dropoff_location"],
            "clarification_message": "ஏற்றும் மற்றும் இறக்கும் இடங்களைத் தெரிவிக்கவும்.",
            "is_complete": False,
            "next_action": "clarification",
            "error": None,
        }

        response = self.client.post(
            "/api/v1/ai/text-request", json={"text": "காய்கறிகளை அனுப்ப வேண்டும்"}
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertFalse(body["is_complete"])
        self.assertEqual(body["detected_language"], "ta")
        self.assertEqual(body["missing_fields"], ["pickup_location", "dropoff_location"])
        self.assertTrue(body["clarification_message"])

    @patch("app.main.run_cargo_agent")
    def test_multi_turn_request_passes_existing_request(self, run_agent):
        existing = CargoRequest(
            pickup_location="Dambulla",
            cargo_description="vegetables",
            detected_language=SupportedLanguage.ENGLISH,
        )
        run_agent.return_value = {
            "cargo_request": CargoRequest(
                pickup_location="Dambulla",
                dropoff_location="Colombo",
                cargo_description="vegetables",
                detected_language=SupportedLanguage.ENGLISH,
            ),
            "missing_fields": [],
            "is_complete": True,
            "next_action": "ready",
        }

        response = self.client.post(
            "/api/v1/ai/text-request",
            json={"text": "Send them to Colombo", "existing_request": existing.model_dump(mode="json")},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["is_complete"])
        run_agent.assert_called_once_with("Send them to Colombo", existing_request=existing)

    def test_voice_upload_rejects_unsupported_extension(self):
        response = self.client.post(
            "/api/v1/ai/voice-request",
            files={"audio": ("dispatch.exe", io.BytesIO(b"not audio"), "application/octet-stream")},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["next_action"], "error")
        self.assertIn("error", response.json())

    @patch("app.main.run_voice_cargo_agent")
    def test_voice_upload_passes_language_and_existing_request_and_returns_transcript(self, run_voice):
        prior_request = CargoRequest(
            pickup_location="Dambulla",
            cargo_description="vegetables",
            detected_language=SupportedLanguage.TAMIL,
        )
        updated_request = CargoRequest(
            pickup_location="Dambulla",
            dropoff_location="Colombo",
            cargo_description="vegetables",
            detected_language=SupportedLanguage.TAMIL,
        )
        run_voice.return_value = VoiceAgentResult(
            transcription=VoiceTranscription(
                transcript="கொழும்புக்கு அனுப்புங்கள்",
                detected_language=None,
                latency_seconds=0.1,
                language_hint=SupportedLanguage.TAMIL,
            ),
            agent_state={
                "cargo_request": updated_request,
                "missing_fields": [],
                "is_complete": True,
                "next_action": "ready",
            },
        )

        response = self.client.post(
            "/api/v1/ai/voice-request",
            files={"audio": ("recording.webm", io.BytesIO(b"test audio"), "audio/webm")},
            data={
                "language_hint": "ta",
                "existing_request": prior_request.model_dump_json(),
            },
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["transcription"], "கொழும்புக்கு அனுப்புங்கள்")
        self.assertEqual(body["detected_language"], "ta")
        self.assertTrue(body["is_complete"])
        run_voice.assert_called_once()
        self.assertEqual(run_voice.call_args.kwargs["language_hint"], SupportedLanguage.TAMIL)
        self.assertEqual(run_voice.call_args.kwargs["existing_request"], prior_request)

    @patch("app.main.run_cargo_agent", side_effect=RuntimeError("provider credential detail"))
    def test_agent_exception_returns_safe_structured_error(self, _run_agent):
        response = self.client.post(
            "/api/v1/ai/text-request", json={"text": "Move vegetables"}
        )
        self.assertEqual(response.status_code, 500)
        body = response.json()
        self.assertEqual(body["next_action"], "error")
        self.assertIn("error", body)
        self.assertNotIn("provider credential detail", response.text)

    def test_text_validation_rejects_blank_input(self):
        response = self.client.post("/api/v1/ai/text-request", json={"text": "  "})
        self.assertEqual(response.status_code, 422)

    @patch("app.main.order_completion_service.complete")
    def test_order_completion_first_conversation_message(self, complete):
        draft = OrderDraft(cargo_type="Cabbage", language="ta")
        complete.return_value = self.completion_result(
            draft,
            missing=["quantity", "unit"],
            question="சரக்கின் அளவு எவ்வளவு?",
            language="ta",
        )

        response = self.client.post(
            "/api/v1/ai/order-completion",
            json={"message": "முட்டைக்கோஸ் அனுப்ப வேண்டும்", "language": "ta"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["updated_order_draft"]["cargo_type"], "Cabbage")
        self.assertEqual(body["missing_fields"], ["quantity", "unit"])
        self.assertFalse(body["is_ready"])
        self.assertEqual(body["detected_language"], "ta")
        complete.assert_called_once_with(
            latest_user_message="முட்டைக்கோஸ் அனுப்ப வேண்டும்",
            existing_order_draft=None,
            conversation_language="ta",
        )

    @patch("app.main.order_completion_service.complete")
    def test_order_completion_second_message_passes_existing_draft(self, complete):
        existing = OrderDraft(cargo_type="Cabbage", quantity=10, unit="bags")
        updated = OrderDraft(cargo_type="Cabbage", quantity=10, unit="bags", weight_kg=200)
        complete.return_value = self.completion_result(
            updated, missing=["deadline"], question="What is the delivery deadline?"
        )

        response = self.client.post(
            "/api/v1/ai/order-completion",
            json={
                "message": "The weight is 200 kg",
                "existing_order_draft": existing.model_dump(mode="json"),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["updated_order_draft"]["weight_kg"], 200)
        complete.assert_called_once_with(
            latest_user_message="The weight is 200 kg",
            existing_order_draft=existing,
            conversation_language=None,
        )

    @patch("app.main.order_completion_service.complete")
    def test_order_completion_api_multi_turn_preserves_map_coordinates(self, complete):
        first_draft = OrderDraft(
            cargo_type="vegetables",
            pickup_label="Dambulla",
            pickup_latitude=7.8731,
            pickup_longitude=80.6517,
            language="en",
        )
        complete.return_value = self.completion_result(
            first_draft,
            missing=["dropoff_label", "dropoff_latitude", "dropoff_longitude"],
            question="Where should the vegetables be delivered?",
        )
        first_response = self.client.post(
            "/api/v1/ai/order-completion",
            json={"message": "Vegetables from Dambulla", "language": "en"},
        )
        self.assertEqual(first_response.status_code, 200)
        returned_draft = first_response.json()["updated_order_draft"]

        completed_draft = OrderDraft(
            **{
                **returned_draft,
                "dropoff_label": "Colombo",
                "dropoff_latitude": 6.9271,
                "dropoff_longitude": 79.8612,
            }
        )
        complete.return_value = self.completion_result(completed_draft, ready=True)
        second_response = self.client.post(
            "/api/v1/ai/order-completion",
            json={
                "message": "Deliver to Colombo",
                "language": "en",
                "existing_order_draft": returned_draft,
            },
        )

        self.assertEqual(second_response.status_code, 200)
        self.assertTrue(second_response.json()["is_ready"])
        second_request_draft = complete.call_args.kwargs["existing_order_draft"]
        self.assertEqual(second_request_draft.pickup_latitude, 7.8731)
        self.assertEqual(second_request_draft.pickup_longitude, 80.6517)
        self.assertEqual(second_response.json()["updated_order_draft"]["pickup_latitude"], 7.8731)
        self.assertEqual(second_response.json()["updated_order_draft"]["pickup_longitude"], 80.6517)

    @patch("app.main.order_completion_service.complete")
    def test_order_completion_returns_missing_fields(self, complete):
        complete.return_value = self.completion_result(
            missing=["weight_kg", "deadline", "pickup_latitude"],
            question="What is the total cargo weight in kilograms?",
        )
        response = self.client.post(
            "/api/v1/ai/order-completion", json={"message": "Continue"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["missing_fields"],
            ["weight_kg", "deadline", "pickup_latitude"],
        )
        self.assertEqual(response.json()["validation_errors"], [])

    @patch("app.main.order_completion_service.complete")
    def test_order_completion_returns_ready_draft(self, complete):
        draft = OrderDraft(
            cargo_type="Cabbage",
            quantity=25,
            unit="bags",
            weight_kg=500,
            deadline=datetime.now(timezone.utc) + timedelta(days=1),
            pickup_label="Welimada",
            pickup_latitude=6.9,
            pickup_longitude=80.9,
            dropoff_label="Colombo",
            dropoff_latitude=6.95,
            dropoff_longitude=79.9,
        )
        complete.return_value = self.completion_result(draft, ready=True)
        response = self.client.post(
            "/api/v1/ai/order-completion", json={"message": "Confirm the details"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["is_ready"])
        self.assertEqual(response.json()["missing_fields"], [])
        self.assertIsNone(response.json()["next_question"])

    def test_order_completion_rejects_invalid_request(self):
        response = self.client.post(
            "/api/v1/ai/order-completion", json={"message": "   ", "language": "fr"}
        )
        self.assertEqual(response.status_code, 422)
        body = response.json()
        self.assertIn("updated_order_draft", body)
        self.assertFalse(body["is_ready"])
        self.assertTrue(body["validation_errors"])
        self.assertEqual(body["error"], "Request validation failed.")

    @patch(
        "app.main.order_completion_service.complete",
        side_effect=RuntimeError("sensitive Gemini configuration detail"),
    )
    def test_order_completion_gemini_error_is_safe(self, _complete):
        response = self.client.post(
            "/api/v1/ai/order-completion", json={"message": "Add the deadline"}
        )
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("sensitive Gemini configuration detail", response.text)
        body = response.json()
        self.assertEqual(
            set(body),
            {
                "updated_order_draft", "missing_fields", "validation_errors",
                "is_ready", "next_question", "detected_language", "error",
            },
        )
        self.assertFalse(body["is_ready"])
        self.assertIn("temporarily unavailable", body["error"])


if __name__ == "__main__":
    unittest.main()
