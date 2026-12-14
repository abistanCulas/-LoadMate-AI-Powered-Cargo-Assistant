"""
Unit tests for Gemini Structured Cargo Extraction Service.
All tests use mock genai clients and do not require a real Gemini API key or network access.
"""

import os
import unittest
from unittest.mock import MagicMock, patch

from google.genai import errors

from app.schemas.cargo import (
    CargoCategory,
    CargoExtractInput,
    CargoRequest,
    SupportedLanguage,
    VehicleType,
)
from app.services.gemini_extractor import (
    DEFAULT_GEMINI_MODEL,
    SYSTEM_INSTRUCTION,
    GeminiAPIError,
    GeminiCargoExtractor,
    GeminiExtractionError,
    GeminiRateLimitError,
    GeminiServiceUnavailableError,
    GeminiTimeoutError,
    InvalidResponseError,
    MissingAPIKeyError,
    detect_cleared_fields,
    extract_cargo,
    merge_cargo_requests,
    sanitize_secret,
)


class TestGeminiCargoExtractor(unittest.TestCase):

    def setUp(self):
        """Set up a mock client for tests."""
        self.mock_client = MagicMock()
        self.extractor = GeminiCargoExtractor(
            api_key="mock_test_key",
            model="gemini-2.5-flash",
            client=self.mock_client,
        )

    def _create_mock_response(self, cargo_req: CargoRequest, as_text_only: bool = False):
        """Helper to create a mock GenerateContentResponse."""
        mock_resp = MagicMock()
        if as_text_only:
            mock_resp.parsed = None
            mock_resp.text = cargo_req.model_dump_json()
        else:
            mock_resp.parsed = cargo_req
            mock_resp.text = cargo_req.model_dump_json()
        return mock_resp

    # 1. Tamil Extraction
    def test_extract_tamil_complete(self):
        """Test extracting a complete cargo dispatch request in Tamil script."""
        mock_cargo = CargoRequest(
            pickup_location="யாழ்ப்பாணம்",
            dropoff_location="கொழும்பு",
            cargo_description="50 மூட்டை வெங்காயம்",
            cargo_category=CargoCategory.AGRICULTURAL_PRODUCE,
            vehicle_type=VehicleType.DIMO_BATTA,
            contact_phone="0771234567",
            detected_language=SupportedLanguage.TAMIL,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(mock_cargo)

        text = "யாழ்ப்பாணத்திலிருந்து கொழும்புக்கு 50 மூட்டை வெங்காயம் கொண்டு செல்ல வேண்டும். டிமோ பட்டா வாகனம் தேவை. தொலைபேசி: 0771234567"
        result = self.extractor.extract(text)

        self.assertTrue(result.is_complete)
        self.assertEqual(result.detected_language, SupportedLanguage.TAMIL)
        self.assertEqual(result.pickup_location, "யாழ்ப்பாணம்")
        self.assertEqual(result.dropoff_location, "கொழும்பு")
        self.assertEqual(result.cargo_description, "50 மூட்டை வெங்காயம்")
        self.assertEqual(result.cargo_category, CargoCategory.AGRICULTURAL_PRODUCE)
        self.assertEqual(result.vehicle_type, VehicleType.DIMO_BATTA)
        self.assertEqual(result.contact_phone, "0771234567")
        self.assertEqual(result.missing_fields, [])

    # 2. Tanglish Extraction
    def test_extract_tanglish_complete(self):
        """Test extracting a cargo request in Tanglish (Tamil written in Latin script)."""
        mock_cargo = CargoRequest(
            pickup_location="Jaffna",
            dropoff_location="Colombo",
            cargo_description="50 mootai onion",
            cargo_category=CargoCategory.AGRICULTURAL_PRODUCE,
            vehicle_type=VehicleType.DIMO_BATTA,
            contact_phone="0771234567",
            detected_language=SupportedLanguage.TAMIL,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(mock_cargo)

        text = "Jaffna la irunthu Colombo ku 50 mootai onion kondu poganum. Dimo batta venum. Call 0771234567"
        result = self.extractor.extract(text)

        self.assertTrue(result.is_complete)
        self.assertEqual(result.detected_language, SupportedLanguage.TAMIL)
        self.assertEqual(result.pickup_location, "Jaffna")
        self.assertEqual(result.dropoff_location, "Colombo")
        self.assertEqual(result.cargo_description, "50 mootai onion")

    # 3. Sinhala Extraction
    def test_extract_sinhala_complete(self):
        """Test extracting a complete cargo dispatch request in Sinhala script."""
        mock_cargo = CargoRequest(
            pickup_location="පෑලියගොඩ",
            dropoff_location="මීගමුව",
            cargo_description="මාළු පෙට්ටි 15ක්",
            cargo_category=CargoCategory.AGRICULTURAL_PRODUCE,
            vehicle_type=VehicleType.DIMO_BATTA,
            pickup_time="අද සවස 4ට",
            contact_phone="0712345678",
            detected_language=SupportedLanguage.SINHALA,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(mock_cargo)

        text = "පෑලියගොඩ සිට මීගමුවට මාළු පෙට්ටි 15ක් ප්‍රවාහනය කිරීමට ඩිමෝ බට්ටෙක් අවශ්‍යයි. අද සවස 4ට. දුරකථන 0712345678"
        result = self.extractor.extract(text)

        self.assertTrue(result.is_complete)
        self.assertEqual(result.detected_language, SupportedLanguage.SINHALA)
        self.assertEqual(result.pickup_location, "පෑලියගොඩ")
        self.assertEqual(result.dropoff_location, "මීගමුව")
        self.assertEqual(result.cargo_description, "මාළු පෙට්ටි 15ක්")
        self.assertEqual(result.cargo_category, CargoCategory.AGRICULTURAL_PRODUCE)
        self.assertEqual(result.vehicle_type, VehicleType.DIMO_BATTA)
        self.assertEqual(result.pickup_time, "අද සවස 4ට")
        self.assertEqual(result.contact_phone, "0712345678")

    # 4. Singlish Extraction
    def test_extract_singlish_complete(self):
        """Test extracting a cargo request in Singlish (Sinhala written in Latin script)."""
        mock_cargo = CargoRequest(
            pickup_location="Peliyagoda Fish Market",
            dropoff_location="Negombo",
            cargo_description="15 fish boxes",
            cargo_category=CargoCategory.AGRICULTURAL_PRODUCE,
            vehicle_type=VehicleType.DIMO_BATTA,
            contact_phone="0712345678",
            detected_language=SupportedLanguage.SINHALA,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(mock_cargo)

        text = "Peliyagoda fish market eke idan Negombo walata malu petti 15k danna Dimo battek ona. 0712345678"
        result = self.extractor.extract(text)

        self.assertTrue(result.is_complete)
        self.assertEqual(result.detected_language, SupportedLanguage.SINHALA)
        self.assertEqual(result.pickup_location, "Peliyagoda Fish Market")
        self.assertEqual(result.dropoff_location, "Negombo")
        self.assertEqual(result.cargo_description, "15 fish boxes")

    # 5. English Extraction
    def test_extract_english_complete(self):
        """Test extracting a complete cargo dispatch request in English."""
        mock_cargo = CargoRequest(
            pickup_location="Pettah",
            dropoff_location="Kandy",
            cargo_description="50 bags of cement",
            cargo_category=CargoCategory.BUILDING_MATERIALS,
            estimated_weight_kg=2500.0,
            vehicle_type=VehicleType.LIGHT_LORRY,
            pickup_time="today by 5 PM",
            contact_phone="0777654321",
            special_instructions="Need 2 helpers for unloading",
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(mock_cargo)

        text = "Need a light lorry to move 50 bags of cement from Pettah to Kandy today by 5 PM. Call 077 765 4321. Need 2 helpers for unloading."
        result = self.extractor.extract(text)

        self.assertTrue(result.is_complete)
        self.assertEqual(result.detected_language, SupportedLanguage.ENGLISH)
        self.assertEqual(result.pickup_location, "Pettah")
        self.assertEqual(result.dropoff_location, "Kandy")
        self.assertEqual(result.cargo_description, "50 bags of cement")
        self.assertEqual(result.cargo_category, CargoCategory.BUILDING_MATERIALS)
        self.assertEqual(result.estimated_weight_kg, 2500.0)
        self.assertEqual(result.vehicle_type, VehicleType.LIGHT_LORRY)
        self.assertEqual(result.contact_phone, "0777654321")
        self.assertEqual(result.special_instructions, "Need 2 helpers for unloading")

    # 6. Incomplete Request (English)
    def test_extract_incomplete_missing_dropoff(self):
        """Test an incomplete request missing dropoff location returns clarification."""
        mock_cargo = CargoRequest(
            pickup_location="Pettah Manning Market",
            cargo_description="20 sacks of carrots",
            vehicle_type=VehicleType.DIMO_BATTA,
            detected_language=SupportedLanguage.ENGLISH,
            clarification_message="Where would you like the carrots delivered?",
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(mock_cargo)

        text = "Need a Dimo Batta to transport 20 sacks of carrots from Pettah Manning Market"
        result = self.extractor.extract(text)

        self.assertFalse(result.is_complete)
        self.assertIn("dropoff_location", result.missing_fields)
        self.assertEqual(result.pickup_location, "Pettah Manning Market")
        self.assertEqual(result.cargo_description, "20 sacks of carrots")
        self.assertIsNotNone(result.clarification_message)
        self.assertIn("delivered", result.clarification_message)

    # 7. Incomplete Request in Sinhala (Clarification in Sinhala)
    def test_extract_incomplete_sinhala_clarification(self):
        """Test an incomplete Sinhala request returns clarification message in Sinhala."""
        mock_cargo = CargoRequest(
            pickup_location="නුවර",
            cargo_description="එළවළු පෙට්ටි 20ක්",
            detected_language=SupportedLanguage.SINHALA,
            clarification_message="කරුණාකර භාණ්ඩ බාන ස්ථානය (dropoff location) සඳහන් කරන්න.",
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(mock_cargo)

        text = "නුවර ඉඳන් එළවළු පෙට්ටි 20ක් ගෙනියන්න ඕනේ"
        result = self.extractor.extract(text)

        self.assertFalse(result.is_complete)
        self.assertIn("dropoff_location", result.missing_fields)
        self.assertEqual(result.detected_language, SupportedLanguage.SINHALA)
        self.assertIsNotNone(result.clarification_message)
        self.assertIn("කරුණාකර", result.clarification_message)

    # 8. Incomplete Request in Tamil (Clarification in Tamil)
    def test_extract_incomplete_tamil_clarification(self):
        """Test an incomplete Tamil request returns clarification message in Tamil."""
        mock_cargo = CargoRequest(
            pickup_location="மட்டக்களப்பு",
            cargo_description="30 மூட்டை நெல்",
            detected_language=SupportedLanguage.TAMIL,
            clarification_message="தயவுசெய்து பொருட்களை இறக்க வேண்டிய இடத்தை குறிப்பிடவும்.",
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(mock_cargo)

        text = "மட்டக்களப்பிலிருந்து 30 மூட்டை நெல் கொண்டு செல்ல வேண்டும்"
        result = self.extractor.extract(text)

        self.assertFalse(result.is_complete)
        self.assertIn("dropoff_location", result.missing_fields)
        self.assertEqual(result.detected_language, SupportedLanguage.TAMIL)
        self.assertIsNotNone(result.clarification_message)
        self.assertIn("தயவுசெய்து", result.clarification_message)

    # 9. Multi-turn Update: Completing Missing Field
    def test_multi_turn_completes_missing_dropoff(self):
        """Test providing missing dropoff location in turn 2 produces complete request."""
        # Previous state from turn 1
        turn1_request = CargoRequest(
            pickup_location="Pettah Manning Market",
            cargo_description="20 sacks of carrots",
            cargo_category=CargoCategory.AGRICULTURAL_PRODUCE,
            vehicle_type=VehicleType.DIMO_BATTA,
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.assertFalse(turn1_request.is_complete)
        self.assertIn("dropoff_location", turn1_request.missing_fields)

        # In turn 2, user provides dropoff location
        turn2_extracted = CargoRequest(
            dropoff_location="Kadawatha Junction",
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(turn2_extracted)

        result = self.extractor.extract(
            input_data="Deliver to Kadawatha Junction please",
            existing_request=turn1_request,
        )

        self.assertTrue(result.is_complete)
        self.assertEqual(result.pickup_location, "Pettah Manning Market")
        self.assertEqual(result.dropoff_location, "Kadawatha Junction")
        self.assertEqual(result.cargo_description, "20 sacks of carrots")
        self.assertEqual(result.vehicle_type, VehicleType.DIMO_BATTA)
        self.assertEqual(result.missing_fields, [])
        self.assertIsNone(result.clarification_message)

    # 10. Multi-turn Update: Modifying Fields and Adding Phone
    def test_multi_turn_modifies_existing_fields(self):
        """Test multi-turn updates where user amends vehicle and adds contact phone."""
        turn1_request = CargoRequest(
            pickup_location="Colombo Fort",
            dropoff_location="Galle Fort",
            cargo_description="Household furniture",
            vehicle_type=VehicleType.DIMO_BATTA,
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.assertTrue(turn1_request.is_complete)

        turn2_extracted = CargoRequest(
            vehicle_type=VehicleType.LIGHT_LORRY,
            contact_phone="071 234 5678",
            special_instructions="Fragile glass table included",
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(turn2_extracted)

        result = self.extractor.extract(
            input_data="Actually change vehicle to a light lorry, call 071 234 5678 and note fragile glass table",
            existing_request=turn1_request,
        )

        self.assertTrue(result.is_complete)
        # Previously confirmed locations and cargo preserved
        self.assertEqual(result.pickup_location, "Colombo Fort")
        self.assertEqual(result.dropoff_location, "Galle Fort")
        self.assertEqual(result.cargo_description, "Household furniture")
        # Updated fields
        self.assertEqual(result.vehicle_type, VehicleType.LIGHT_LORRY)
        self.assertEqual(result.contact_phone, "0712345678")
        self.assertEqual(result.special_instructions, "Fragile glass table included")

    # 11. Anti-hallucination: Never invent missing fields
    def test_anti_hallucination_leaves_unmentioned_fields_none(self):
        """Test that unmentioned fields are not hallucinated or invented."""
        minimal_req = CargoRequest(
            cargo_description="Boxes",
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(minimal_req)

        result = self.extractor.extract("Need to move some boxes")

        self.assertFalse(result.is_complete)
        self.assertIsNone(result.pickup_location)
        self.assertIsNone(result.dropoff_location)
        self.assertIsNone(result.estimated_weight_kg)
        self.assertIsNone(result.contact_phone)
        self.assertIsNone(result.pickup_time)
        self.assertIsNone(result.special_instructions)
        self.assertEqual(result.vehicle_type, VehicleType.UNSPECIFIED)

    # 12. Missing API Key Exception
    def test_missing_api_key_raises_exception(self):
        """Test MissingAPIKeyError is raised when API key is not configured."""
        with patch.dict(os.environ, {}, clear=True):
            # Ensure GEMINI_API_KEY is not in env
            os.environ.pop("GEMINI_API_KEY", None)
            extractor = GeminiCargoExtractor(api_key=None, client=None)
            with self.assertRaises(MissingAPIKeyError):
                extractor.extract("Need a truck from Pettah to Kandy", raise_on_error=True)

    # 13. Missing API Key Graceful Fallback
    def test_missing_api_key_graceful_fallback(self):
        """Test fallback CargoRequest is returned when raise_on_error=False and API key is missing."""
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("GEMINI_API_KEY", None)
            extractor = GeminiCargoExtractor(api_key=None, client=None)
            result = extractor.extract("Need a truck from Pettah to Kandy", raise_on_error=False)

            self.assertFalse(result.is_complete)
            self.assertIsNotNone(result.clarification_message)
            self.assertIn("GEMINI_API_KEY", result.clarification_message)

    # 14. API Error Handling (APIError raised)
    def test_api_error_raises_gemini_api_error(self):
        """Test GeminiAPIError is raised when Google API throws an APIError."""
        self.mock_client.models.generate_content.side_effect = errors.APIError(
            500,
            {"error": {"message": "Internal server error"}},
        )

        with self.assertRaises(GeminiAPIError):
            self.extractor.extract("Need truck from Colombo to Galle", raise_on_error=True)

    # 15. API Error Graceful Fallback
    def test_api_error_graceful_fallback(self):
        """Test fallback CargoRequest is returned when raise_on_error=False on APIError."""
        self.mock_client.models.generate_content.side_effect = errors.APIError(
            429,
            {"error": {"message": "Rate limit exceeded"}},
        )

        result = self.extractor.extract("Need truck from Colombo to Galle", raise_on_error=False)
        self.assertFalse(result.is_complete)
        self.assertIsNotNone(result.clarification_message)
        self.assertIn("unavailable", result.clarification_message.lower())

    # 16. Invalid Response Handling
    def test_invalid_json_response_raises_invalid_response_error(self):
        """Test InvalidResponseError is raised when Gemini response is malformed."""
        mock_resp = MagicMock()
        mock_resp.parsed = None
        mock_resp.text = "this is not valid json at all {{{"
        self.mock_client.models.generate_content.return_value = mock_resp

        with self.assertRaises(InvalidResponseError):
            self.extractor.extract("Move 10 boxes", raise_on_error=True)

    # 17. Empty Response Handling
    def test_empty_response_raises_invalid_response_error(self):
        """Test InvalidResponseError is raised when Gemini returns empty content."""
        mock_resp = MagicMock()
        mock_resp.parsed = None
        mock_resp.text = ""
        mock_resp.candidates = []
        self.mock_client.models.generate_content.return_value = mock_resp

        with self.assertRaises(InvalidResponseError):
            self.extractor.extract("Move 10 boxes", raise_on_error=True)

    # 18. API Key Security & Redaction
    def test_api_key_redaction_and_security(self):
        """Verify API keys are never leaked in error messages, logs, or __repr__."""
        secret_key = "AIzaSyDTestSecretApiKey1234567890abcdef"
        extractor = GeminiCargoExtractor(
            api_key=secret_key,
            client=self.mock_client,
        )

        # 1. Check __repr__ does not reveal the secret key
        repr_str = repr(extractor)
        self.assertNotIn(secret_key, repr_str)
        self.assertIn("api_key_configured=True", repr_str)

        # 2. Check sanitize_secret masks the key
        raw_error = f"Failed to call https://generativelanguage.googleapis.com?key={secret_key}"
        sanitized = sanitize_secret(raw_error, secret_key)
        self.assertNotIn(secret_key, sanitized)
        self.assertIn("[REDACTED", sanitized)

        # 3. Check exceptions raised by extract do not leak the key
        self.mock_client.models.generate_content.side_effect = errors.APIError(
            403,
            {"error": {"message": f"Unauthorized key {secret_key}"}},
        )
        try:
            extractor.extract("Pettah to Kandy", raise_on_error=True)
            self.fail("Expected GeminiAPIError to be raised")
        except GeminiAPIError as exc:
            self.assertNotIn(secret_key, str(exc))

    # 19. CargoExtractInput Model Support
    def test_extract_with_cargo_extract_input_model(self):
        """Test extract accepts a CargoExtractInput instance."""
        mock_cargo = CargoRequest(
            pickup_location="Kurunegala",
            dropoff_location="Dambulla",
            cargo_description="Cabbage bags",
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(mock_cargo)

        payload = CargoExtractInput(text="Transport cabbage bags from Kurunegala to Dambulla")
        result = self.extractor.extract(payload)

        self.assertTrue(result.is_complete)
        self.assertEqual(result.pickup_location, "Kurunegala")
        self.assertEqual(result.dropoff_location, "Dambulla")

    # 20. Convenience Function extract_cargo
    def test_convenience_extract_cargo_function(self):
        """Test the top-level extract_cargo function."""
        mock_cargo = CargoRequest(
            pickup_location="Gampaha",
            dropoff_location="Colombo",
            cargo_description="Garment rolls",
            cargo_category=CargoCategory.COMMERCIAL_PARCELS,
            vehicle_type=VehicleType.LIGHT_LORRY,
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(mock_cargo)

        result = extract_cargo(
            text="Garment rolls from Gampaha to Colombo",
            client=self.mock_client,
        )
        self.assertTrue(result.is_complete)
        self.assertEqual(result.pickup_location, "Gampaha")

    # 21. JSON Text Parsing with Code Fences
    def test_json_text_response_fallback_with_markdown_fences(self):
        """Test parsing when Gemini returns raw JSON wrapped in markdown code blocks."""
        json_payload = (
            "```json\n"
            "{\n"
            '  "pickup_location": "Negombo",\n'
            '  "dropoff_location": "Katunayake",\n'
            '  "cargo_description": "Luggage bags",\n'
            '  "vehicle_type": "three_wheeler",\n'
            '  "detected_language": "en"\n'
            "}\n"
            "```"
        )
        mock_resp = MagicMock()
        mock_resp.parsed = None
        mock_resp.text = json_payload
        self.mock_client.models.generate_content.return_value = mock_resp

        result = self.extractor.extract("Three-wheeler for luggage from Negombo to Katunayake")
        self.assertTrue(result.is_complete)
        self.assertEqual(result.pickup_location, "Negombo")
        self.assertEqual(result.dropoff_location, "Katunayake")
        self.assertEqual(result.vehicle_type, VehicleType.THREE_WHEELER)

    # 22. Empty Input Handling
    def test_empty_or_whitespace_input(self):
        """Test empty input returns incomplete CargoRequest without calling API."""
        result = self.extractor.extract("   ")
        self.assertFalse(result.is_complete)
        self.assertEqual(
            set(result.missing_fields),
            {"pickup_location", "dropoff_location", "cargo_description"},
        )
        # Verify API was not called
        self.mock_client.models.generate_content.assert_not_called()

    # 23. Weight Estimation Restrictions: Anti-Hallucination in System Instructions
    def test_system_instruction_weight_restrictions(self):
        """Verify SYSTEM_INSTRUCTION strictly prohibits assuming standard cargo/bag weights."""
        self.assertNotIn("reasonably estimable", SYSTEM_INSTRUCTION)
        self.assertNotIn("50kg cement bag", SYSTEM_INSTRUCTION)
        self.assertIn("NEVER assume standard bag weights", SYSTEM_INSTRUCTION)
        self.assertIn("mathematically derivable", SYSTEM_INSTRUCTION)

    # 24. Weight Estimation Restrictions: Unspecified Bag Weight Returns None
    def test_weight_not_estimated_for_unspecified_bag_weights(self):
        """Verify weight is NOT estimated or assumed for bags without explicit weights."""
        mock_cargo = CargoRequest(
            pickup_location="Pettah",
            dropoff_location="Kandy",
            cargo_description="50 bags of cement",
            quantity="50 bags",
            estimated_weight_kg=None,  # Not assumed as 2500kg (50kg x 50)
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(mock_cargo)

        result = self.extractor.extract("Need to transport 50 bags of cement from Pettah to Kandy")
        self.assertTrue(result.is_complete)
        self.assertIsNone(result.estimated_weight_kg)
        self.assertEqual(result.quantity, "50 bags")
        self.assertEqual(result.cargo_description, "50 bags of cement")

    # 25. Weight Extraction: Explicitly Stated
    def test_weight_extracted_when_explicitly_stated(self):
        """Verify weight is extracted when explicitly provided in kilograms or tons."""
        mock_cargo = CargoRequest(
            pickup_location="Nuwara Eliya",
            dropoff_location="Colombo",
            cargo_description="Potatoes",
            estimated_weight_kg=750.0,
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(mock_cargo)

        result = self.extractor.extract("Need to move 750kg of potatoes from Nuwara Eliya to Colombo")
        self.assertTrue(result.is_complete)
        self.assertEqual(result.estimated_weight_kg, 750.0)

    # 26. Weight Extraction: Mathematically Derivable from User Numbers
    def test_weight_extracted_when_mathematically_derivable(self):
        """Verify weight is extracted when mathematically calculated from explicit user values."""
        mock_cargo = CargoRequest(
            pickup_location="Peliyagoda",
            dropoff_location="Kandy",
            cargo_description="20 bags of fertilizer, 25kg each",
            quantity="20 bags",
            estimated_weight_kg=500.0,  # 20 * 25kg = 500kg
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(mock_cargo)

        result = self.extractor.extract("20 bags of fertilizer, 25kg each, from Peliyagoda to Kandy")
        self.assertTrue(result.is_complete)
        self.assertEqual(result.estimated_weight_kg, 500.0)

    # 27. Prompt Verification: Weight Restriction Instructions Passed to Gemini
    def test_prompt_contains_weight_restriction_instructions(self):
        """Verify prompt sent to Gemini includes strict weight rules."""
        mock_cargo = CargoRequest(
            pickup_location="Colombo",
            dropoff_location="Galle",
            cargo_description="Boxes",
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(mock_cargo)

        self.extractor.extract("Move boxes from Colombo to Galle")
        args, kwargs = self.mock_client.models.generate_content.call_args
        prompt = kwargs.get("contents") or args[0]
        self.assertIn("Strict weight rule", prompt)
        self.assertIn("NEVER assume standard bag weights", prompt)

    # 28. Multi-Turn: Correcting Existing Locations
    def test_multi_turn_corrects_pickup_and_dropoff_locations(self):
        """Verify user can explicitly correct pickup and dropoff locations while preserving cargo."""
        turn1_request = CargoRequest(
            pickup_location="Peliyagoda Fish Market",
            dropoff_location="Negombo",
            cargo_description="15 fish boxes",
            cargo_category=CargoCategory.AGRICULTURAL_PRODUCE,
            vehicle_type=VehicleType.DIMO_BATTA,
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.assertTrue(turn1_request.is_complete)

        turn2_extracted = CargoRequest(
            pickup_location="Colombo Fort",
            dropoff_location="Galle Fort",
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(turn2_extracted)

        result = self.extractor.extract(
            input_data="Actually change pickup to Colombo Fort and destination to Galle Fort",
            existing_request=turn1_request,
        )

        self.assertTrue(result.is_complete)
        self.assertEqual(result.pickup_location, "Colombo Fort")
        self.assertEqual(result.dropoff_location, "Galle Fort")
        self.assertEqual(result.cargo_description, "15 fish boxes")
        self.assertEqual(result.vehicle_type, VehicleType.DIMO_BATTA)

    # 29. Multi-Turn: Correcting Cargo Details and Category
    def test_multi_turn_corrects_cargo_details(self):
        """Verify user can correct cargo description, category, and quantity while preserving locations."""
        turn1_request = CargoRequest(
            pickup_location="Pettah",
            dropoff_location="Kandy",
            cargo_description="50 bags of cement",
            cargo_category=CargoCategory.BUILDING_MATERIALS,
            quantity="50 bags",
            vehicle_type=VehicleType.LIGHT_LORRY,
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.assertTrue(turn1_request.is_complete)

        turn2_extracted = CargoRequest(
            cargo_description="20 boxes of tiles",
            quantity="20 boxes",
            cargo_category=CargoCategory.BUILDING_MATERIALS,
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(turn2_extracted)

        result = self.extractor.extract(
            input_data="Correction: it is not cement, it is 20 boxes of tiles",
            existing_request=turn1_request,
        )

        self.assertTrue(result.is_complete)
        self.assertEqual(result.cargo_description, "20 boxes of tiles")
        self.assertEqual(result.quantity, "20 boxes")
        self.assertEqual(result.pickup_location, "Pettah")
        self.assertEqual(result.dropoff_location, "Kandy")
        self.assertEqual(result.vehicle_type, VehicleType.LIGHT_LORRY)

    # 30. Multi-Turn: Correcting Vehicle Type
    def test_multi_turn_corrects_vehicle_type(self):
        """Verify user can explicitly change vehicle type from Dimo Batta to Light Lorry."""
        turn1_request = CargoRequest(
            pickup_location="Colombo",
            dropoff_location="Kandy",
            cargo_description="10 wooden crates",
            vehicle_type=VehicleType.DIMO_BATTA,
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.assertEqual(turn1_request.vehicle_type, VehicleType.DIMO_BATTA)

        turn2_extracted = CargoRequest(
            vehicle_type=VehicleType.LIGHT_LORRY,
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(turn2_extracted)

        result = self.extractor.extract(
            input_data="Change vehicle to a light lorry please",
            existing_request=turn1_request,
        )

        self.assertEqual(result.vehicle_type, VehicleType.LIGHT_LORRY)
        self.assertEqual(result.pickup_location, "Colombo")
        self.assertEqual(result.cargo_description, "10 wooden crates")

    # 31. Multi-Turn: Correcting Vehicle Type to Unspecified
    def test_multi_turn_corrects_vehicle_type_to_unspecified(self):
        """Verify user can reset vehicle preference to unspecified / any vehicle."""
        turn1_request = CargoRequest(
            pickup_location="Colombo",
            dropoff_location="Kandy",
            cargo_description="10 wooden crates",
            vehicle_type=VehicleType.DIMO_BATTA,
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.assertEqual(turn1_request.vehicle_type, VehicleType.DIMO_BATTA)

        turn2_extracted = CargoRequest(
            vehicle_type=VehicleType.UNSPECIFIED,
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(turn2_extracted)

        result = self.extractor.extract(
            input_data="Actually any vehicle is fine, no vehicle preference",
            existing_request=turn1_request,
        )

        self.assertEqual(result.vehicle_type, VehicleType.UNSPECIFIED)
        self.assertEqual(result.pickup_location, "Colombo")
        self.assertEqual(result.cargo_description, "10 wooden crates")

    # 32. Multi-Turn: Explicitly Clearing Special Instructions
    def test_multi_turn_clears_special_instructions(self):
        """Verify user can explicitly remove special instructions."""
        turn1_request = CargoRequest(
            pickup_location="Colombo",
            dropoff_location="Galle",
            cargo_description="Household goods",
            special_instructions="Need 2 helpers for loading",
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.assertEqual(turn1_request.special_instructions, "Need 2 helpers for loading")

        turn2_extracted = CargoRequest(
            cleared_fields=["special_instructions"],
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(turn2_extracted)

        result = self.extractor.extract(
            input_data="Please remove special instructions",
            existing_request=turn1_request,
        )

        self.assertIsNone(result.special_instructions)
        self.assertEqual(result.pickup_location, "Colombo")
        self.assertEqual(result.dropoff_location, "Galle")
        self.assertEqual(result.cargo_description, "Household goods")

    # 33. Multi-Turn: Explicitly Clearing Pickup Time
    def test_multi_turn_clears_pickup_time(self):
        """Verify user can explicitly clear pickup time."""
        turn1_request = CargoRequest(
            pickup_location="Colombo",
            dropoff_location="Galle",
            cargo_description="Household goods",
            pickup_time="Today at 3 PM",
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.assertEqual(turn1_request.pickup_time, "Today at 3 PM")

        turn2_extracted = CargoRequest(
            cleared_fields=["pickup_time"],
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(turn2_extracted)

        result = self.extractor.extract(
            input_data="Clear the pickup time, I will confirm later",
            existing_request=turn1_request,
        )

        self.assertIsNone(result.pickup_time)
        self.assertEqual(result.pickup_location, "Colombo")

    # 34. Multi-Turn: Explicitly Clearing Contact Phone
    def test_multi_turn_clears_contact_phone(self):
        """Verify user can explicitly clear contact phone number."""
        turn1_request = CargoRequest(
            pickup_location="Colombo",
            dropoff_location="Galle",
            cargo_description="Household goods",
            contact_phone="0771234567",
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.assertEqual(result_phone := turn1_request.contact_phone, "0771234567")

        turn2_extracted = CargoRequest(
            cleared_fields=["contact_phone"],
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(turn2_extracted)

        result = self.extractor.extract(
            input_data="Remove contact phone number",
            existing_request=turn1_request,
        )

        self.assertIsNone(result.contact_phone)
        self.assertEqual(result.pickup_location, "Colombo")

    # 35. Multi-Turn: Explicitly Clearing Estimated Weight
    def test_multi_turn_clears_estimated_weight(self):
        """Verify user can explicitly remove estimated weight."""
        turn1_request = CargoRequest(
            pickup_location="Colombo",
            dropoff_location="Galle",
            cargo_description="Commercial parcels",
            estimated_weight_kg=1200.0,
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.assertEqual(turn1_request.estimated_weight_kg, 1200.0)

        turn2_extracted = CargoRequest(
            cleared_fields=["estimated_weight_kg"],
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(turn2_extracted)

        result = self.extractor.extract(
            input_data="Remove weight, I am not sure about the weight",
            existing_request=turn1_request,
        )

        self.assertIsNone(result.estimated_weight_kg)
        self.assertEqual(result.pickup_location, "Colombo")

    # 36. Multi-Turn: Safely Clearing Mandatory Field (Dropoff Location)
    def test_multi_turn_clears_mandatory_field_safely(self):
        """Verify clearing a mandatory field marks request incomplete with proper clarification."""
        turn1_request = CargoRequest(
            pickup_location="Colombo",
            dropoff_location="Galle",
            cargo_description="Boxes",
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.assertTrue(turn1_request.is_complete)

        turn2_extracted = CargoRequest(
            cleared_fields=["dropoff_location"],
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_client.models.generate_content.return_value = self._create_mock_response(turn2_extracted)

        result = self.extractor.extract(
            input_data="Remove dropoff location, destination not decided yet",
            existing_request=turn1_request,
        )

        self.assertFalse(result.is_complete)
        self.assertIsNone(result.dropoff_location)
        self.assertIn("dropoff_location", result.missing_fields)
        self.assertEqual(result.pickup_location, "Colombo")
        self.assertEqual(result.cargo_description, "Boxes")
        self.assertIsNotNone(result.clarification_message)

    # 37. Clearing Fields: Multilingual Intent Detection Helper
    def test_detect_cleared_fields_multilingual(self):
        """Verify detect_cleared_fields detects clearing across English, Sinhala, and Tamil."""
        # English
        cleared_en = detect_cleared_fields("Please remove special instructions and clear pickup time")
        self.assertIn("special_instructions", cleared_en)
        self.assertIn("pickup_time", cleared_en)

        # Vehicle preference
        cleared_veh = detect_cleared_fields("Any vehicle is fine, no vehicle preference")
        self.assertIn("vehicle_type", cleared_veh)

        # Sinhala / Singlish
        cleared_si = detect_cleared_fields("vishesh upades epa, phone number eka ain karanna")
        self.assertIn("special_instructions", cleared_si)
        self.assertIn("contact_phone", cleared_si)

        # Tamil
        cleared_ta = detect_cleared_fields("kurippugal vendam, phone number ai neekkavum")
        self.assertIn("special_instructions", cleared_ta)
        self.assertIn("contact_phone", cleared_ta)

    # 38. merge_cargo_requests with Explicit cleared_fields Parameter
    def test_merge_cargo_requests_explicit_cleared_fields_parameter(self):
        """Test merge_cargo_requests accepts cleared_fields parameter directly."""
        existing = CargoRequest(
            pickup_location="Colombo",
            dropoff_location="Kandy",
            cargo_description="Boxes",
            special_instructions="Fragile glass",
            pickup_time="Tomorrow 8 AM",
            vehicle_type=VehicleType.DIMO_BATTA,
        )
        extracted = CargoRequest(
            contact_phone="0771234567",
        )

        merged = merge_cargo_requests(
            existing=existing,
            extracted=extracted,
            cleared_fields=["special_instructions", "pickup_time", "vehicle_type"],
        )

        self.assertIsNone(merged.special_instructions)
        self.assertIsNone(merged.pickup_time)
        self.assertEqual(merged.vehicle_type, VehicleType.UNSPECIFIED)
        self.assertEqual(merged.contact_phone, "0771234567")
        self.assertEqual(merged.pickup_location, "Colombo")
        self.assertEqual(merged.dropoff_location, "Kandy")

    # 39. Security: Sanitization of JSON and Headers
    def test_sanitize_secret_json_and_headers(self):
        """Verify sanitize_secret masks keys in JSON format and headers."""
        raw_json = '{"error": "Unauthorized", "api_key": "mySecretKey12345", "status": 401}'
        sanitized = sanitize_secret(raw_json, "mySecretKey12345")
        self.assertNotIn("mySecretKey12345", sanitized)
        self.assertIn("[REDACTED]", sanitized)

        raw_header = "x-goog-api-key: mySecretKey12345"
        sanitized_header = sanitize_secret(raw_header, "mySecretKey12345")
        self.assertNotIn("mySecretKey12345", sanitized_header)
        self.assertIn("[REDACTED]", sanitized_header)

    # 40. Security: GeminiExtractionError Auto-Sanitizes Messages
    def test_gemini_extraction_error_auto_sanitizes_message(self):
        """Verify GeminiExtractionError and subclasses sanitize error strings on init."""
        secret = "AIzaSyDTestSecretApiKey1234567890abcdef"
        err = GeminiAPIError(f"API request failed with key={secret}")
        self.assertNotIn(secret, str(err))
        self.assertNotIn(secret, repr(err))
        self.assertIn("[REDACTED", str(err))

    # 41. Security: Extractor String Representation Does Not Leak Key
    def test_extractor_str_representation(self):
        """Verify str() and repr() of GeminiCargoExtractor never leak the API key."""
        secret = "secret_key_12345_very_confidential"
        extractor = GeminiCargoExtractor(api_key=secret, client=self.mock_client)
        self.assertNotIn(secret, str(extractor))
        self.assertNotIn(secret, repr(extractor))
        self.assertIn("api_key_configured=True", str(extractor))

    # 42. Timeout and Retry Configuration
    def test_http_options_configuration(self):
        """Verify http_options are configured with timeout and retry limits."""
        extractor = GeminiCargoExtractor(
            api_key="mock_key",
            timeout=25.0,
            max_retries=2,
            max_total_timeout=45.0,
            client=self.mock_client,
        )
        opts = extractor._create_http_options()
        self.assertEqual(opts.timeout, 25000)
        self.assertEqual(opts.retry_options.attempts, 2)
        self.assertIn(503, opts.retry_options.http_status_codes)

    # 43. Timeout Error Handling
    def test_request_timeout_raises_gemini_timeout_error(self):
        """Verify timeout raises GeminiTimeoutError when raise_on_error=True."""
        import httpx
        self.mock_client.models.generate_content.side_effect = httpx.ReadTimeout("Request read timed out")
        with self.assertRaises(GeminiTimeoutError):
            self.extractor.extract("Need truck from Colombo to Galle", raise_on_error=True)

    # 44. Timeout Error Fallback
    def test_request_timeout_graceful_fallback(self):
        """Verify timeout returns fallback CargoRequest when raise_on_error=False."""
        import httpx
        self.mock_client.models.generate_content.side_effect = httpx.ReadTimeout("Request read timed out")
        result = self.extractor.extract("Need truck from Colombo to Galle", raise_on_error=False)
        self.assertFalse(result.is_complete)
        self.assertIn("timed out", result.clarification_message.lower())

    # 45. 503 Service Unavailable Exception Mapping
    def test_503_raises_service_unavailable_error(self):
        """Verify 503 API error maps to GeminiServiceUnavailableError."""
        self.mock_client.models.generate_content.side_effect = errors.APIError(
            503,
            {"error": {"code": 503, "message": "Model experiencing high demand"}},
        )
        with self.assertRaises(GeminiServiceUnavailableError):
            self.extractor.extract("Need truck from Colombo to Galle", raise_on_error=True)

    # 46. 429 Rate Limit Exception Mapping
    def test_429_raises_rate_limit_error(self):
        """Verify 429 API error maps to GeminiRateLimitError."""
        self.mock_client.models.generate_content.side_effect = errors.APIError(
            429,
            {"error": {"code": 429, "message": "Rate limit exceeded"}},
        )
        with self.assertRaises(GeminiRateLimitError):
            self.extractor.extract("Need truck from Colombo to Galle", raise_on_error=True)


    # 47. Default Gemini Model Configuration
    def test_default_gemini_model_constant(self):
        """Verify DEFAULT_GEMINI_MODEL is gemini-3.1-flash-lite."""
        self.assertEqual(DEFAULT_GEMINI_MODEL, "gemini-3.1-flash-lite")

    def test_default_model_initialization(self):
        """Verify GeminiCargoExtractor defaults to gemini-3.1-flash-lite when no model specified."""
        with patch.dict(os.environ, {}, clear=False):
            # Ensure GEMINI_MODEL is not set in environment during this check
            os.environ.pop("GEMINI_MODEL", None)
            extractor = GeminiCargoExtractor(
                api_key="mock_key",
                client=self.mock_client,
            )
            self.assertEqual(extractor.model, "gemini-3.1-flash-lite")


if __name__ == "__main__":
    unittest.main()
