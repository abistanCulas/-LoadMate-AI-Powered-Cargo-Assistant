"""Focused checks for the Backend-ready OrderDraft schema."""

import unittest
from datetime import datetime, timedelta, timezone

from app.schemas.order_draft import OrderDraft
from app.services.order_readiness import validate_order_readiness


class TestOrderReadiness(unittest.TestCase):
    def complete_values(self):
        return {
            "cargo_type": "Cabbage",
            "quantity": 25,
            "unit": "bags",
            "weight_kg": 500,
            "deadline": datetime.now(timezone.utc) + timedelta(days=1),
            "handling": ["perishable", "covered"],
            "pickup_label": "Welimada Economic Centre",
            "pickup_latitude": 6.9038,
            "pickup_longitude": 80.9022,
            "dropoff_label": "Peliyagoda Manning Market",
            "dropoff_latitude": 6.9654,
            "dropoff_longitude": 79.8899,
            "language": "si",
        }

    def test_empty_draft_lists_all_required_backend_fields(self):
        result = validate_order_readiness(OrderDraft())
        self.assertFalse(result.is_ready)
        self.assertEqual(
            result.missing_fields,
            [
                "cargo_type", "quantity", "unit", "weight_kg", "deadline",
                "pickup_label", "pickup_latitude", "pickup_longitude",
                "dropoff_label", "dropoff_latitude", "dropoff_longitude",
            ],
        )
        self.assertEqual(result.validation_errors, [])

    def test_complete_valid_draft_is_ready(self):
        draft = OrderDraft.model_validate(self.complete_values())
        result = validate_order_readiness(draft)
        self.assertTrue(result.is_ready)
        self.assertEqual(result.missing_fields, [])
        self.assertEqual(result.validation_errors, [])

    def test_missing_weight(self):
        values = self.complete_values()
        values.pop("weight_kg")
        result = validate_order_readiness(values)
        self.assertIn("weight_kg", result.missing_fields)

    def test_missing_deadline(self):
        values = self.complete_values()
        values.pop("deadline")
        result = validate_order_readiness(values)
        self.assertIn("deadline", result.missing_fields)

    def test_missing_coordinates(self):
        values = self.complete_values()
        for field in (
            "pickup_latitude", "pickup_longitude", "dropoff_latitude", "dropoff_longitude"
        ):
            values.pop(field)
        result = validate_order_readiness(values)
        self.assertEqual(
            result.missing_fields,
            ["pickup_latitude", "pickup_longitude", "dropoff_latitude", "dropoff_longitude"],
        )

    def test_invalid_quantity(self):
        values = self.complete_values()
        values["quantity"] = 0
        result = validate_order_readiness(values)
        self.assertFalse(result.is_ready)
        self.assertTrue(any(error.startswith("quantity:") for error in result.validation_errors))

    def test_invalid_weight(self):
        values = self.complete_values()
        values["weight_kg"] = -1
        result = validate_order_readiness(values)
        self.assertFalse(result.is_ready)
        self.assertTrue(any(error.startswith("weight_kg:") for error in result.validation_errors))

    def test_invalid_coordinates(self):
        values = self.complete_values()
        values["pickup_latitude"] = 91
        values["dropoff_longitude"] = -181
        result = validate_order_readiness(values)
        self.assertFalse(result.is_ready)
        self.assertTrue(any(error.startswith("pickup_latitude:") for error in result.validation_errors))
        self.assertTrue(any(error.startswith("dropoff_longitude:") for error in result.validation_errors))

    def test_past_deadline(self):
        values = self.complete_values()
        values["deadline"] = datetime.now(timezone.utc) - timedelta(minutes=1)
        result = validate_order_readiness(values)
        self.assertFalse(result.is_ready)
        self.assertIn("deadline: must be in the future", result.validation_errors)

    def test_invalid_handling_value(self):
        values = self.complete_values()
        values["handling"] = ["perishable", "keep-upright"]
        result = validate_order_readiness(values)
        self.assertFalse(result.is_ready)
        self.assertTrue(any(error.startswith("handling:") for error in result.validation_errors))

    def test_unsupported_language(self):
        values = self.complete_values()
        values["language"] = "unknown"
        result = validate_order_readiness(values)
        self.assertFalse(result.is_ready)
        self.assertTrue(any(error.startswith("language:") for error in result.validation_errors))


if __name__ == "__main__":
    unittest.main()
