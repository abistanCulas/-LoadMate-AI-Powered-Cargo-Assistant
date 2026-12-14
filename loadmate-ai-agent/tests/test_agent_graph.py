"""
Unit tests for LoadMate Stage 2: LangGraph Agent Decision Loop.
All tests use mocked Gemini responses and do not consume real API quota.
"""

import unittest
from unittest.mock import MagicMock, patch

from app.agent.graph import (
    create_cargo_agent,
    route_decision,
    run_cargo_agent,
)
from app.agent.nodes import (
    clarification_node,
    decision_node,
    extract_cargo_node,
    make_extract_cargo_node,
    ready_node,
    validate_cargo_node,
)
from app.agent.state import (
    AgentState,
    NextAction,
    create_initial_state,
)
from app.schemas.cargo import (
    CargoCategory,
    CargoRequest,
    SupportedLanguage,
    VehicleType,
)
from app.services.gemini_extractor import (
    GeminiCargoExtractor,
    GeminiExtractionError,
    GeminiTimeoutError,
)


class TestAgentGraph(unittest.TestCase):
    """Test suite for LangGraph Agent Decision Loop."""

    def setUp(self):
        """Set up a mock extractor for each test."""
        self.mock_extractor = MagicMock(spec=GeminiCargoExtractor)

    # 1. Complete English request
    def test_complete_english_request(self):
        """Test a complete English request routes to ready_node with NextAction.READY."""
        mock_cargo = CargoRequest(
            pickup_location="Dambulla Dedicated Economic Centre",
            dropoff_location="Pettah Manning Market",
            cargo_description="20 sacks of fresh cabbage",
            cargo_category=CargoCategory.AGRICULTURAL_PRODUCE,
            vehicle_type=VehicleType.DIMO_BATTA,
            quantity="20 sacks",
            estimated_weight_kg=None,  # Not specified, must remain None
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_extractor.extract.return_value = mock_cargo

        user_msg = "I need to dispatch 20 sacks of fresh cabbage from Dambulla Dedicated Economic Centre to Pettah Manning Market with a Dimo Batta."
        state = run_cargo_agent(user_message=user_msg, extractor=self.mock_extractor)

        self.mock_extractor.extract.assert_called_once()
        self.assertTrue(state["is_complete"])
        self.assertEqual(state["missing_fields"], [])
        self.assertEqual(state["next_action"], NextAction.READY.value)
        self.assertIsNone(state["clarification_message"])
        self.assertIsNone(state["error"])

        req = state["cargo_request"]
        self.assertIsNotNone(req)
        self.assertEqual(req.pickup_location, "Dambulla Dedicated Economic Centre")
        self.assertEqual(req.dropoff_location, "Pettah Manning Market")
        self.assertEqual(req.cargo_description, "20 sacks of fresh cabbage")
        self.assertIsNone(req.estimated_weight_kg)
        self.assertEqual(req.detected_language, SupportedLanguage.ENGLISH)

    # 2. Incomplete Tamil request
    def test_incomplete_tamil_request(self):
        """Test an incomplete Tamil request missing dropoff routes to clarification_node."""
        mock_cargo = CargoRequest(
            pickup_location="யாழ்ப்பாணம்",
            dropoff_location=None,  # Missing dropoff
            cargo_description="50 மூட்டை வெங்காயம்",
            cargo_category=CargoCategory.AGRICULTURAL_PRODUCE,
            vehicle_type=VehicleType.DIMO_BATTA,
            detected_language=SupportedLanguage.TAMIL,
            is_complete=False,
            missing_fields=["dropoff_location"],
            clarification_message="தயவுசெய்து பொருட்களை இறக்க வேண்டிய இடத்தை (dropoff location) குறிப்பிடவும்.",
        )
        self.mock_extractor.extract.return_value = mock_cargo

        user_msg = "யாழ்ப்பாணத்திலிருந்து 50 மூட்டை வெங்காயம் அனுப்ப வேண்டும். டிமோ பட்டா வாகனம் தேவை."
        state = run_cargo_agent(user_message=user_msg, extractor=self.mock_extractor)

        self.assertFalse(state["is_complete"])
        self.assertIn("dropoff_location", state["missing_fields"])
        self.assertEqual(state["next_action"], NextAction.CLARIFICATION.value)
        self.assertIsNotNone(state["clarification_message"])
        self.assertIn("இறக்க", state["clarification_message"])
        self.assertEqual(state["detected_language"], SupportedLanguage.TAMIL)

    # 3. Incomplete Sinhala request
    def test_incomplete_sinhala_request(self):
        """Test an incomplete Sinhala request missing pickup routes to clarification_node."""
        mock_cargo = CargoRequest(
            pickup_location=None,  # Missing pickup
            dropoff_location="මහනුවර",
            cargo_description="තේ කොළ පෙට්ටි 15ක්",
            cargo_category=CargoCategory.AGRICULTURAL_PRODUCE,
            vehicle_type=VehicleType.DIMO_BATTA,
            detected_language=SupportedLanguage.SINHALA,
            is_complete=False,
            missing_fields=["pickup_location"],
            clarification_message="කරුණාකර භාණ්ඩ පටවන ස්ථානය (pickup location) සඳහන් කරන්න.",
        )
        self.mock_extractor.extract.return_value = mock_cargo

        user_msg = "මහනුවරට තේ කොළ පෙට්ටි 15ක් ඩිමෝ බට්ටෙක්ගෙන් ගෙනියන්න ඕන."
        state = run_cargo_agent(user_message=user_msg, extractor=self.mock_extractor)

        self.assertFalse(state["is_complete"])
        self.assertIn("pickup_location", state["missing_fields"])
        self.assertEqual(state["next_action"], NextAction.CLARIFICATION.value)
        self.assertIsNotNone(state["clarification_message"])
        self.assertIn("පටවන", state["clarification_message"])
        self.assertEqual(state["detected_language"], SupportedLanguage.SINHALA)

    # 4. Complete Tanglish request
    def test_complete_tanglish_request(self):
        """Test a complete Tanglish request routes to ready_node."""
        mock_cargo = CargoRequest(
            pickup_location="Dambulla",
            dropoff_location="Colombo",
            cargo_description="20 vegetable boxes",
            cargo_category=CargoCategory.AGRICULTURAL_PRODUCE,
            vehicle_type=VehicleType.DIMO_BATTA,
            quantity="20 boxes",
            detected_language=SupportedLanguage.TAMIL,
            is_complete=True,
            missing_fields=[],
        )
        self.mock_extractor.extract.return_value = mock_cargo

        user_msg = "Dambulla la irunthu Colombo ku 20 vegetable boxes kondu poganum Dimo batta la."
        state = run_cargo_agent(user_message=user_msg, extractor=self.mock_extractor)

        self.assertTrue(state["is_complete"])
        self.assertEqual(state["missing_fields"], [])
        self.assertEqual(state["next_action"], NextAction.READY.value)
        self.assertIsNone(state["clarification_message"])
        self.assertEqual(state["cargo_request"].pickup_location, "Dambulla")
        self.assertEqual(state["cargo_request"].dropoff_location, "Colombo")

    # 5. Multi-turn conversation
    def test_multi_turn_conversation_flow(self):
        """Test multi-turn flow: partial request in Turn 1, completion in Turn 2."""
        # Turn 1: user provides pickup and cargo only
        turn1_cargo = CargoRequest(
            pickup_location="Peliyagoda Fish Market",
            dropoff_location=None,
            cargo_description="15 boxes of fresh fish",
            cargo_category=CargoCategory.AGRICULTURAL_PRODUCE,
            vehicle_type=VehicleType.DIMO_BATTA,
            detected_language=SupportedLanguage.ENGLISH,
            is_complete=False,
            missing_fields=["dropoff_location"],
        )
        self.mock_extractor.extract.return_value = turn1_cargo

        turn1_state = run_cargo_agent(
            user_message="I need to transport 15 boxes of fresh fish from Peliyagoda Fish Market.",
            extractor=self.mock_extractor,
        )

        self.assertFalse(turn1_state["is_complete"])
        self.assertEqual(turn1_state["missing_fields"], ["dropoff_location"])
        self.assertEqual(turn1_state["next_action"], NextAction.CLARIFICATION.value)
        self.assertIsNotNone(turn1_state["clarification_message"])

        # Turn 2: user provides missing dropoff location
        turn2_extracted = CargoRequest(
            dropoff_location="Kandy Market",
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_extractor.extract.return_value = turn2_extracted

        turn2_state = run_cargo_agent(
            user_message="Deliver them to Kandy Market.",
            existing_request=turn1_state["cargo_request"],
            extractor=self.mock_extractor,
        )

        self.assertTrue(turn2_state["is_complete"])
        self.assertEqual(turn2_state["missing_fields"], [])
        self.assertEqual(turn2_state["next_action"], NextAction.READY.value)
        self.assertIsNone(turn2_state["clarification_message"])

        # Verify preserved previous confirmed information and new information
        final_req = turn2_state["cargo_request"]
        self.assertEqual(final_req.pickup_location, "Peliyagoda Fish Market")
        self.assertEqual(final_req.dropoff_location, "Kandy Market")
        self.assertEqual(final_req.cargo_description, "15 boxes of fresh fish")
        self.assertEqual(final_req.vehicle_type, VehicleType.DIMO_BATTA)

    # 6. User correcting pickup location
    def test_user_correcting_pickup_location(self):
        """Test user explicitly updating/correcting pickup location in a multi-turn conversation."""
        existing_req = CargoRequest(
            pickup_location="Colombo Fort",
            dropoff_location="Galle Face",
            cargo_description="Executive office desk and chairs",
            cargo_category=CargoCategory.FURNITURE_APPLIANCES,
            vehicle_type=VehicleType.LIGHT_LORRY,
            detected_language=SupportedLanguage.ENGLISH,
            is_complete=True,
            missing_fields=[],
        )

        correction_extracted = CargoRequest(
            pickup_location="Negombo Beach Road",  # Corrected pickup
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_extractor.extract.return_value = correction_extracted

        state = run_cargo_agent(
            user_message="Actually, change pickup to Negombo Beach Road instead of Colombo Fort.",
            existing_request=existing_req,
            extractor=self.mock_extractor,
        )

        self.assertTrue(state["is_complete"])
        self.assertEqual(state["next_action"], NextAction.READY.value)
        req = state["cargo_request"]
        self.assertEqual(req.pickup_location, "Negombo Beach Road")  # Updated
        self.assertEqual(req.dropoff_location, "Galle Face")          # Preserved
        self.assertEqual(req.cargo_description, "Executive office desk and chairs")  # Preserved
        self.assertEqual(req.vehicle_type, VehicleType.LIGHT_LORRY)  # Preserved

    # 7. Extraction API failure
    def test_extraction_api_failure_handling(self):
        """Test API failure is captured gracefully in error state and routes to clarification."""
        self.mock_extractor.extract.side_effect = GeminiExtractionError("Gemini 503 model overloaded")

        state = run_cargo_agent(
            user_message="Need lorry from Colombo to Kandy for 10 bags cement",
            extractor=self.mock_extractor,
        )

        self.assertFalse(state["is_complete"])
        self.assertEqual(state["next_action"], NextAction.CLARIFICATION.value)
        self.assertIsNotNone(state["error"])
        self.assertIn("503", state["error"])
        self.assertIsNotNone(state["clarification_message"])
        self.assertIn("temporary", state["clarification_message"].lower())

    # 8. Missing fields routing to clarification
    def test_missing_fields_routing_to_clarification(self):
        """Verify conditional router directs incomplete requests to clarification_node."""
        state: AgentState = {
            "user_message": "Send boxes",
            "is_complete": False,
            "missing_fields": ["pickup_location", "dropoff_location"],
            "next_action": NextAction.CLARIFICATION.value,
        }
        dest = route_decision(state)
        self.assertEqual(dest, "clarification_node")

    # 9. Complete fields routing to ready node
    def test_complete_fields_routing_to_ready(self):
        """Verify conditional router directs complete requests to ready_node."""
        state: AgentState = {
            "user_message": "Complete details",
            "is_complete": True,
            "missing_fields": [],
            "next_action": NextAction.READY.value,
        }
        dest = route_decision(state)
        self.assertEqual(dest, "ready_node")

    # 10. Anti-hallucination: weight remains None when not provided
    def test_anti_hallucination_weight_preservation(self):
        """Verify estimated_weight_kg is never hallucinated or assumed for standard items."""
        mock_cargo = CargoRequest(
            pickup_location="Peliyagoda",
            dropoff_location="Kelaniya",
            cargo_description="50 bags of cement",
            estimated_weight_kg=None,  # Anti-hallucination
            detected_language=SupportedLanguage.ENGLISH,
        )
        self.mock_extractor.extract.return_value = mock_cargo

        state = run_cargo_agent(
            user_message="Need transport for 50 bags of cement from Peliyagoda to Kelaniya",
            extractor=self.mock_extractor,
        )

        self.assertTrue(state["is_complete"])
        self.assertIsNone(state["cargo_request"].estimated_weight_kg)

    # 11. Individual node tests: validate_cargo_node
    def test_validate_cargo_node_identifies_missing(self):
        """Test validate_cargo_node correctly detects missing mandatory fields."""
        partial = CargoRequest(
            pickup_location="Colombo",
            cargo_description=None,
            dropoff_location="Galle",
        )
        initial_state: AgentState = {
            "cargo_request": partial,
            "is_complete": True,  # Intentionally wrong, should be corrected
            "missing_fields": [],
        }
        output = validate_cargo_node(initial_state)
        self.assertFalse(output["is_complete"])
        self.assertIn("cargo_description", output["missing_fields"])

    # 12. Individual node tests: decision_node
    def test_decision_node_evaluation(self):
        """Test decision_node logic for ready vs clarification."""
        # Complete case
        complete_state: AgentState = {
            "is_complete": True,
            "missing_fields": [],
            "error": None,
        }
        self.assertEqual(decision_node(complete_state)["next_action"], NextAction.READY.value)

        # Incomplete case
        incomplete_state: AgentState = {
            "is_complete": False,
            "missing_fields": ["dropoff_location"],
            "error": None,
        }
        self.assertEqual(decision_node(incomplete_state)["next_action"], NextAction.CLARIFICATION.value)

        # Error case
        error_state: AgentState = {
            "is_complete": True,
            "missing_fields": [],
            "error": "API timeout",
        }
        self.assertEqual(decision_node(error_state)["next_action"], NextAction.CLARIFICATION.value)

    # 13. Individual node tests: clarification_node languages
    def test_clarification_node_multilingual(self):
        """Test clarification_node produces polite prompts across Sinhala, Tamil, and English."""
        # Sinhala missing dropoff
        si_state: AgentState = {
            "detected_language": SupportedLanguage.SINHALA,
            "missing_fields": ["dropoff_location"],
            "cargo_request": CargoRequest(
                pickup_location="දඹුල්ල",
                cargo_description="එළවළු",
                detected_language=SupportedLanguage.SINHALA,
            ),
        }
        si_out = clarification_node(si_state)
        self.assertIn("බාන ස්ථානය", si_out["clarification_message"])

        # Tamil missing pickup
        ta_state: AgentState = {
            "detected_language": SupportedLanguage.TAMIL,
            "missing_fields": ["pickup_location"],
            "cargo_request": CargoRequest(
                dropoff_location="கொழும்பு",
                cargo_description="காய்கறிகள்",
                detected_language=SupportedLanguage.TAMIL,
            ),
        }
        ta_out = clarification_node(ta_state)
        self.assertIn("ஏற்ற வேண்டிய இடத்தை", ta_out["clarification_message"])

        # English missing dropoff
        en_state: AgentState = {
            "detected_language": SupportedLanguage.ENGLISH,
            "missing_fields": ["dropoff_location"],
            "cargo_request": CargoRequest(pickup_location="Kandy", cargo_description="Tea leaves"),
        }
        en_out = clarification_node(en_state)
        self.assertIn("dropoff location", en_out["clarification_message"])

    def test_explicit_hint_controls_clarification_language(self):
        cases = (
            (SupportedLanguage.SINHALA, SupportedLanguage.TAMIL, "බාන ස්ථානය"),
            (SupportedLanguage.TAMIL, SupportedLanguage.ENGLISH, "இறக்க வேண்டிய இடத்தை"),
            (SupportedLanguage.ENGLISH, SupportedLanguage.SINHALA, "dropoff location"),
        )
        for hint, detected, expected_text in cases:
            with self.subTest(language_hint=hint):
                state: AgentState = {
                    "language_hint": hint,
                    "detected_language": detected,
                    "missing_fields": ["dropoff_location"],
                }
                output = clarification_node(state)
                self.assertIn(expected_text, output["clarification_message"])

    # 14. Individual node tests: ready_node
    def test_ready_node_finalizes_request(self):
        """Test ready_node guarantees clean state for backend dispatch handoff."""
        req = CargoRequest(
            pickup_location="Pettah",
            dropoff_location="Kandy",
            cargo_description="20 sacks rice",
            clarification_message="Old question",
        )
        state: AgentState = {
            "cargo_request": req,
            "is_complete": False,
            "missing_fields": ["dropoff_location"],
        }
        out = ready_node(state)
        self.assertTrue(out["is_complete"])
        self.assertEqual(out["missing_fields"], [])
        self.assertIsNone(out["clarification_message"])
        self.assertEqual(out["next_action"], NextAction.READY.value)
        self.assertIsNone(out["cargo_request"].clarification_message)

    # 15. Empty user input handling
    def test_empty_user_input(self):
        """Test empty or whitespace message returns clarification without crashing."""
        state = run_cargo_agent(user_message="   ", extractor=self.mock_extractor)
        self.assertFalse(state["is_complete"])
        self.assertEqual(state["next_action"], NextAction.CLARIFICATION.value)
        self.mock_extractor.extract.assert_not_called()


if __name__ == "__main__":
    unittest.main()
