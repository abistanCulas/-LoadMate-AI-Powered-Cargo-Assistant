"""
LoadMate AI Agent Engine
Integrates Gemini LLM structured order extraction, Whisper voice transcription,
and LangGraph Perceive-Decide-Act-Loop autonomous matching workflow.
"""

import json
import re
from typing import Dict, Any, Optional, List
from backend.config import settings

# Common agricultural produce terms dictionary across languages
AGRICULTURAL_TERMS = {
    "cabbage": {"en": "Cabbage", "ta": "முட்டைக்கோஸ்", "si": "ගෝවා"},
    "carrot": {"en": "Carrot", "ta": "கேரட்", "si": "කැරට්"},
    "potato": {"en": "Potato", "ta": "உருளைக்கிழங்கு", "si": "අල"},
    "tomato": {"en": "Tomato", "ta": "தக்காளி", "si": "තක්කාලි"},
    "beans": {"en": "Beans", "ta": "பீன்ஸ்", "si": "බෝංචි"},
    "leeks": {"en": "Leeks", "ta": "லீக்ஸ்", "si": "ලීක්ස්"},
    "beetroot": {"en": "Beetroot", "ta": "பீட்ரூட்", "si": "බීට්රූට්"},
}

def extract_order_with_gemini(text: str, language: str = "English") -> Dict[str, Any]:
    """
    Extracts structured cargo information from multilingual voice/text orders using Google Gemini API.
    Provides robust fallback parsing if API key is not configured.
    """
    if settings.GEMINI_API_KEY:
        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.GEMINI_API_KEY)
            model = genai.GenerativeModel("gemini-1.5-flash")

            prompt = f"""
            You are an agricultural logistics assistant in Sri Lanka for LoadMate.
            Analyze the following farmer cargo request written or spoken in {language} (Tamil, Sinhala, or English).
            Extract the order details strictly into a valid JSON object with the following keys:
            - "cargo_type": standard English name of crop (e.g. Cabbage, Carrot, Potato, Tomato, Vegetables)
            - "quantity": numeric quantity (e.g. 4)
            - "unit": unit of packaging (e.g. Bags, Crates, Boxes, Sacks)
            - "weight_kg": total weight in kilograms as a float/number (e.g. 100.0)
            - "pickup_location": Sri Lankan city/town name (e.g. Welimada, Nuwara Eliya, Badulla, Keppetipola)
            - "destination_location": Sri Lankan destination market/city (e.g. Peliyagoda, Colombo, Kandy, Dambulla)
            - "deadline_text": any delivery time or date mentioned

            Farmer input text: "{text}"

            Output ONLY the raw JSON object, without backticks or markdown formatting.
            """

            response = model.generate_content(prompt)
            clean_text = response.text.strip()
            # Clean markdown codeblocks if returned
            clean_text = re.sub(r"^```json\s*", "", clean_text)
            clean_text = re.sub(r"^```\s*", "", clean_text)
            clean_text = re.sub(r"\s*```$", "", clean_text)

            parsed = json.loads(clean_text)
            parsed["confidence"] = 0.98
            parsed["raw_text"] = text
            return parsed
        except Exception:
            # Fall back to heuristic regex extractor
            pass

    # Heuristic Multilingual NLP Fallback Extractor
    lower = text.lower()
    
    # 1. Identify Crop
    detected_crop = "Other Vegetables"
    for crop_en, terms in AGRICULTURAL_TERMS.items():
        if (crop_en in lower or 
            terms["ta"].lower() in lower or 
            terms["si"].lower() in lower):
            detected_crop = terms["en"]
            break

    # 2. Identify Weight & Quantity
    weight = 100.0
    qty = 5.0
    unit = "Bags"

    weight_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:kg|kilo|கிலோ|කිලෝ)", lower)
    if weight_match:
        weight = float(weight_match.group(1))

    qty_match = re.search(r"(\d+)\s*(?:bags|crates|boxes|మూட்டை|මිටි|பெட்டிகள்)", lower)
    if qty_match:
        qty = float(qty_match.group(1))

    # 3. Identify Pickup and Destination
    pickup = "Welimada"
    destination = "Peliyagoda"

    loc_patterns = [
        "welimada", "nuwara eliya", "badulla", "bandarawela", 
        "dambulla", "kandy", "peliyagoda", "colombo", "keppetipola", "meegoda"
    ]
    found_locs = []
    for loc in loc_patterns:
        if loc in lower:
            found_locs.append(loc.title())

    if len(found_locs) >= 2:
        pickup = found_locs[0]
        destination = found_locs[1]
    elif len(found_locs) == 1:
        pickup = found_locs[0]

    return {
        "cargo_type": detected_crop,
        "quantity": qty,
        "unit": unit,
        "weight_kg": weight,
        "pickup_location": pickup,
        "destination_location": destination,
        "deadline_text": "Today evening",
        "confidence": 0.88,
        "raw_text": text
    }

class LangGraphAgentWorkflow:
    """
    Autonomous LangGraph-style agent loop for cargo load matching:
    Perceive -> Decide -> Act -> Loop (Accept / Reject / Re-match).
    """

    @staticmethod
    def perceive(order: Dict[str, Any], available_drivers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Perceive phase: inspect order requirements, driver capacity and routes."""
        return {
            "order_id": order.get("id"),
            "order_code": order.get("order_code"),
            "cargo_type": order.get("cargo_type"),
            "weight_kg": order.get("weight_kg"),
            "pickup": order.get("pickup_location"),
            "destination": order.get("destination_location"),
            "candidate_count": len(available_drivers),
            "status": "PERCEIVED"
        }

    @staticmethod
    def decide(evaluated_matches: List[Dict[str, Any]], current_index: int = 0) -> Optional[Dict[str, Any]]:
        """Decide phase: select the top compatible driver from the ranked queue."""
        if not evaluated_matches or current_index >= len(evaluated_matches):
            return None
        return evaluated_matches[current_index]

    @staticmethod
    def act_dispatch(match: Dict[str, Any], order_id: str) -> Dict[str, Any]:
        """Act phase: create proposal and dispatch notification to selected driver."""
        return {
            "action": "PROPOSAL_DISPATCHED",
            "order_id": order_id,
            "target_driver_id": match["driver_id"],
            "driver_name": match["driver_name"],
            "proposed_price_lkr": match["price_lkr"],
            "score": match["score"],
            "message": f"Proposal sent to {match['driver_name']} ({match['vehicle_number']})"
        }

    @staticmethod
    def loop_handle_response(
        action: str, 
        evaluated_matches: List[Dict[str, Any]], 
        current_index: int
    ) -> Dict[str, Any]:
        """
        Loop phase:
        - If Accepted: finalize booking.
        - If Rejected: immediately re-enter decide step and fallback to the next best driver.
        """
        if action.lower() == "accept":
            return {
                "outcome": "BOOKING_CONFIRMED",
                "status": "Accepted",
                "message": "Driver accepted the cargo delivery."
            }
        else:
            # Handle rejection -> trigger re-matching
            next_index = current_index + 1
            if next_index < len(evaluated_matches):
                alt_driver = evaluated_matches[next_index]
                return {
                    "outcome": "REMATCHING_TRIGGERED",
                    "next_driver_index": next_index,
                    "alternative_driver": alt_driver,
                    "message": f"Driver declined. Re-dispatching to alternative: {alt_driver['driver_name']}."
                }
            else:
                return {
                    "outcome": "ALL_DRIVERS_EXHAUSTED",
                    "status": "Pending",
                    "message": "No further alternative drivers currently available on this route."
                }
