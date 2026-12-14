"""Tests for the separate multilingual OrderDraft conversation service."""

import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

from app.schemas.order_draft import OrderDraft
from app.services.order_completion import (
    OrderCompletionService,
    OrderDraftUpdate,
)


class TestOrderCompletionService(unittest.TestCase):
    def service_for(self, update):
        client = SimpleNamespace(
            models=SimpleNamespace(
                generate_content=MagicMock(return_value=SimpleNamespace(parsed=update))
            )
        )
        extractor = MagicMock()
        extractor.client = client
        extractor.model = "mock-model"
        extractor.api_key = "mock-key"
        extractor._create_http_options.return_value = None
        return OrderCompletionService(extractor=extractor), client

    def complete_draft(self, **overrides):
        data = {
            "cargo_type": "Cabbage",
            "quantity": 25,
            "unit": "bags",
            "weight_kg": 500,
            "deadline": datetime.now(timezone.utc) + timedelta(days=1),
            "handling": ["perishable"],
            "pickup_label": "Welimada",
            "pickup_latitude": 6.9,
            "pickup_longitude": 80.9,
            "dropoff_label": "Colombo",
            "dropoff_latitude": 6.95,
            "dropoff_longitude": 79.9,
            "language": "en",
        }
        data.update(overrides)
        return OrderDraft.model_validate(data)

    def test_initial_cargo_request_extracts_explicit_details(self):
        update = OrderDraftUpdate(
            cargo_type="Carrots",
            quantity=8,
            unit="crates",
            pickup_label="Dambulla",
            dropoff_label="Kandy",
            explicitly_provided_fields=[
                "cargo_type", "quantity", "unit", "pickup_label", "dropoff_label"
            ],
            detected_language="en",
        )
        service, client = self.service_for(update)

        result = service.complete("8 crates of carrots from Dambulla to Kandy")

        self.assertEqual(result.updated_order_draft.cargo_type, "Carrots")
        self.assertEqual(result.updated_order_draft.quantity, 8)
        self.assertEqual(result.updated_order_draft.unit, "crates")
        self.assertIn("weight_kg", result.missing_fields)
        self.assertIn("deadline", result.missing_fields)
        self.assertEqual(result.detected_language, "en")
        client.models.generate_content.assert_called_once()

    def test_missing_weight_is_reported(self):
        update = OrderDraftUpdate()
        service, _ = self.service_for(update)
        result = service.complete("Please continue", self.complete_draft(weight_kg=None))
        self.assertIn("weight_kg", result.missing_fields)
        self.assertEqual(result.next_question, "What is the total cargo weight in kilograms? I won’t estimate it.")

    def test_missing_deadline_is_reported(self):
        draft = self.complete_draft(deadline=None)
        service, _ = self.service_for(OrderDraftUpdate())
        result = service.complete("Please book this cargo", draft)
        self.assertIn("deadline", result.missing_fields)
        self.assertEqual(result.next_question, "What is the delivery deadline? Please include the date and time.")

    def test_multi_turn_draft_preserves_confirmed_values(self):
        existing = self.complete_draft(weight_kg=None, deadline=None)
        update = OrderDraftUpdate(
            weight_kg=120,
            explicitly_provided_fields=["weight_kg"],
        )
        service, _ = self.service_for(update)
        result = service.complete("The total weight is 120 kg", existing)
        self.assertEqual(result.updated_order_draft.cargo_type, "Cabbage")
        self.assertEqual(result.updated_order_draft.quantity, 25)
        self.assertEqual(result.updated_order_draft.weight_kg, 120)
        self.assertIsNone(result.updated_order_draft.deadline)

    def test_existing_values_are_not_overwritten_without_correction(self):
        existing = self.complete_draft(quantity=10)
        update = OrderDraftUpdate(
            quantity=20,
            explicitly_provided_fields=["quantity"],
        )
        service, _ = self.service_for(update)
        result = service.complete("There are 20 bags", existing)
        self.assertEqual(result.updated_order_draft.quantity, 10)

    def test_explicit_correction_updates_confirmed_value(self):
        existing = self.complete_draft(quantity=10)
        update = OrderDraftUpdate(
            quantity=20,
            explicitly_provided_fields=["quantity"],
            explicit_corrections=["quantity"],
        )
        service, _ = self.service_for(update)
        result = service.complete("Correction: make that 20 bags", existing)
        self.assertEqual(result.updated_order_draft.quantity, 20)

    def test_tamil_clarification_is_localized(self):
        update = OrderDraftUpdate(detected_language="ta")
        service, _ = self.service_for(update)
        result = service.complete("சரக்கு அனுப்ப வேண்டும்")
        self.assertEqual(result.detected_language, "ta")
        self.assertIn("எந்த வகையான சரக்கை", result.next_question)

    def test_sinhala_clarification_is_localized(self):
        update = OrderDraftUpdate(detected_language="si")
        service, _ = self.service_for(update)
        result = service.complete("භාණ්ඩ ප්‍රවාහනය කරන්න ඕනෑ")
        self.assertEqual(result.detected_language, "si")
        self.assertIn("භාණ්ඩ වර්ගය", result.next_question)

    def test_weight_is_not_invented(self):
        update = OrderDraftUpdate(
            cargo_type="Onions",
            quantity=10,
            unit="bags",
            explicitly_provided_fields=["cargo_type", "quantity", "unit"],
        )
        service, _ = self.service_for(update)
        result = service.complete("10 bags of onions")
        self.assertIsNone(result.updated_order_draft.weight_kg)
        self.assertIn("weight_kg", result.missing_fields)

    def test_coordinates_are_not_invented_from_place_names(self):
        update = OrderDraftUpdate(
            cargo_type="Mangoes",
            quantity=2,
            unit="crates",
            weight_kg=12,
            deadline=datetime.now(timezone.utc) + timedelta(days=1),
            pickup_label="Galle",
            dropoff_label="Colombo",
            explicitly_provided_fields=[
                "cargo_type", "quantity", "unit", "weight_kg", "deadline",
                "pickup_label", "dropoff_label",
            ],
        )
        service, _ = self.service_for(update)
        result = service.complete("2 crates of mangoes from Galle to Colombo, 12 kg by tomorrow")
        self.assertIsNone(result.updated_order_draft.pickup_latitude)
        self.assertIsNone(result.updated_order_draft.pickup_longitude)
        self.assertIsNone(result.updated_order_draft.dropoff_latitude)
        self.assertIsNone(result.updated_order_draft.dropoff_longitude)
        self.assertIn("pickup_latitude", result.missing_fields)
        self.assertIn("select or confirm the pickup point", result.next_question)

    def test_ready_draft_returns_no_question(self):
        service, _ = self.service_for(OrderDraftUpdate())
        result = service.complete("Everything is confirmed", self.complete_draft())
        self.assertTrue(result.is_ready)
        self.assertEqual(result.missing_fields, [])
        self.assertEqual(result.validation_errors, [])
        self.assertIsNone(result.next_question)


if __name__ == "__main__":
    unittest.main()
