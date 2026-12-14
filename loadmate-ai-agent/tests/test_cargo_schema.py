"""
Unit tests for LoadMate CargoRequest and related schemas.
"""

import unittest
from app.schemas.cargo import (
    CargoCategory,
    CargoExtractInput,
    CargoRequest,
    SupportedLanguage,
    VehicleType,
)


class TestCargoSchema(unittest.TestCase):

    def test_complete_cargo_request(self):
        """Test a fully specified micro-freight cargo request."""
        req = CargoRequest(
            pickup_location="Pettah Manning Market, Colombo",
            dropoff_location="Kadawatha Junction",
            cargo_description="20 sacks of fresh carrots",
            cargo_category=CargoCategory.AGRICULTURAL_PRODUCE,
            estimated_weight_kg=500.0,
            quantity="20 sacks",
            vehicle_type=VehicleType.DIMO_BATTA,
            contact_phone="077-1234567",
            pickup_time="Today at 3:00 PM",
            special_instructions="Need tarpaulin rain cover",
            detected_language=SupportedLanguage.SINHALA,
        )

        self.assertTrue(req.is_complete)
        self.assertEqual(req.missing_fields, [])
        self.assertIsNone(req.clarification_message)
        self.assertEqual(req.contact_phone, "0771234567")
        self.assertEqual(req.vehicle_type, VehicleType.DIMO_BATTA)
        self.assertEqual(req.cargo_category, CargoCategory.AGRICULTURAL_PRODUCE)

    def test_incomplete_cargo_request_missing_dropoff(self):
        """Test an incomplete request missing the dropoff location."""
        req = CargoRequest(
            pickup_location="Kandy Town",
            cargo_description="Double door refrigerator and washing machine",
            vehicle_type=VehicleType.DIMO_BATTA,
            detected_language=SupportedLanguage.ENGLISH,
        )

        self.assertFalse(req.is_complete)
        self.assertIn("dropoff_location", req.missing_fields)
        self.assertNotIn("pickup_location", req.missing_fields)
        self.assertNotIn("cargo_description", req.missing_fields)
        self.assertIsNotNone(req.clarification_message)
        self.assertIn("dropoff location", req.clarification_message)

    def test_incomplete_cargo_request_missing_all_mandatory_fields(self):
        """Test when no mandatory fields are provided."""
        req = CargoRequest(
            contact_phone="0712345678",
            detected_language=SupportedLanguage.ENGLISH,
        )

        self.assertFalse(req.is_complete)
        self.assertEqual(
            set(req.missing_fields),
            {"pickup_location", "dropoff_location", "cargo_description"},
        )
        self.assertIsNotNone(req.clarification_message)

    def test_sinhala_fallback_clarification(self):
        """Test Sinhala clarification fallback message."""
        req = CargoRequest(
            cargo_description="වෙළඳසැල් බඩු වගයක්",
            detected_language=SupportedLanguage.SINHALA,
        )
        self.assertFalse(req.is_complete)
        self.assertIn("කරුණාකර", req.clarification_message)

    def test_tamil_fallback_clarification(self):
        """Test Tamil clarification fallback message."""
        req = CargoRequest(
            cargo_description="மர சாமான்கள்",
            detected_language=SupportedLanguage.TAMIL,
        )
        self.assertFalse(req.is_complete)
        self.assertIn("தயவுசெய்து", req.clarification_message)

    def test_custom_clarification_message_preserved_when_incomplete(self):
        """Test that LLM-provided clarification messages are preserved when incomplete."""
        custom_msg = "Where in Jaffna would you like the cement delivered?"
        req = CargoRequest(
            pickup_location="Jaffna Railway Station",
            cargo_description="50 cement bags",
            detected_language=SupportedLanguage.ENGLISH,
            clarification_message=custom_msg,
        )
        self.assertFalse(req.is_complete)
        self.assertEqual(req.clarification_message, custom_msg)

    def test_phone_normalization(self):
        """Test Sri Lankan phone number cleaning."""
        req1 = CargoRequest(
            pickup_location="A",
            dropoff_location="B",
            cargo_description="C",
            contact_phone="077 123 4567",
        )
        self.assertEqual(req1.contact_phone, "0771234567")

        req2 = CargoRequest(
            pickup_location="A",
            dropoff_location="B",
            cargo_description="C",
            contact_phone="0094 71 999 8888",
        )
        self.assertEqual(req2.contact_phone, "+94719998888")

    def test_vehicle_types_and_defaults(self):
        """Test Sri Lanka micro-freight vehicle types."""
        req = CargoRequest(
            pickup_location="Colombo",
            dropoff_location="Negombo",
            cargo_description="Small envelope/parcel",
            vehicle_type=VehicleType.THREE_WHEELER,
        )
        self.assertEqual(req.vehicle_type, VehicleType.THREE_WHEELER)

    def test_cargo_extract_input(self):
        """Test input payload for single and multi-turn extractions."""
        inp1 = CargoExtractInput(text="Need a dimo batta from Pettah to Kandy for 10 boxes")
        self.assertIsNone(inp1.existing_request)
        self.assertEqual(inp1.text, "Need a dimo batta from Pettah to Kandy for 10 boxes")

        partial = CargoRequest(
            pickup_location="Pettah",
            cargo_description="10 boxes",
        )
        inp2 = CargoExtractInput(
            text="Deliver to Kandy town please",
            existing_request=partial,
        )
        self.assertIsNotNone(inp2.existing_request)
        self.assertEqual(inp2.existing_request.pickup_location, "Pettah")

    def test_json_serialization(self):
        """Test dumping to validated JSON."""
        req = CargoRequest(
            pickup_location="Kurunegala",
            dropoff_location="Dambulla",
            cargo_description="Vegetable crates",
            vehicle_type=VehicleType.DIMO_BATTA,
        )
        json_str = req.model_dump_json()
        self.assertIn('"pickup_location":"Kurunegala"', json_str)
        self.assertIn('"vehicle_type":"dimo_batta"', json_str)
        self.assertIn('"is_complete":true', json_str)


if __name__ == "__main__":
    unittest.main()
