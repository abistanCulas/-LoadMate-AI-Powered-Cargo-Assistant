"""
Cargo schemas for LoadMate micro-freight dispatch agent in Sri Lanka.
Supports multilingual requests in Sinhala (සිංහල), Tamil (தமிழ்), and English.
"""

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


class SupportedLanguage(str, Enum):
    """Languages supported by LoadMate dispatch agent."""
    ENGLISH = "en"
    SINHALA = "si"
    TAMIL = "ta"
    UNKNOWN = "unknown"


class VehicleType(str, Enum):
    """
    Micro-freight vehicle types common in Sri Lanka.
    """
    THREE_WHEELER = "three_wheeler"      # Tuk-tuk / ත්‍රිරෝද රථ / ஆட்டோ (~300-500kg max, small parcels)
    DIMO_BATTA = "dimo_batta"            # Tata Ace / Dimo Batta / ඩිමෝ බට්ටා (~1000kg, market produce & goods)
    LIGHT_LORRY = "light_lorry"          # 10ft - 14ft light lorry / 1.5 - 3.5 ton truck
    HEAVY_LORRY = "heavy_lorry"          # Heavy commercial lorry (over 3.5 tons)
    UNSPECIFIED = "unspecified"          # Not specified or suitable for any vehicle


class CargoCategory(str, Enum):
    """Broad cargo classification for micro-freight handling."""
    AGRICULTURAL_PRODUCE = "agricultural_produce"  # Vegetables, fruits, coconut, paddy, tea leaves
    BUILDING_MATERIALS = "building_materials"      # Cement, sand, bricks, timber, tiles, paint
    FURNITURE_APPLIANCES = "furniture_appliances"  # Beds, refrigerators, sofas, washing machines
    COMMERCIAL_PARCELS = "commercial_parcels"      # Cartons, garment rolls, hardware boxes
    GENERAL = "general"                            # Mixed or uncategorized cargo


class CargoRequest(BaseModel):
    """
    Structured Cargo Request model for micro-freight dispatch.
    
    Includes Sri Lankan micro-freight specific details, multilingual support,
    and completeness/missing-field validation.
    """
    # Location details
    pickup_location: Optional[str] = Field(
        default=None,
        description="Origin address, landmark, or city in Sri Lanka (e.g. 'Pettah Manning Market', 'Kadawatha Junction', 'Kandy Town')."
    )
    dropoff_location: Optional[str] = Field(
        default=None,
        description="Destination address, landmark, or city in Sri Lanka (e.g. 'Moratuwa Galle Road', 'Gampaha Hospital Road')."
    )

    # Cargo details
    cargo_description: Optional[str] = Field(
        default=None,
        description="Nature of goods (e.g. '20 sacks of carrots', 'double-door refrigerator', '10 bags of cement')."
    )
    cargo_category: CargoCategory = Field(
        default=CargoCategory.GENERAL,
        description="Categorized classification of the freight."
    )
    estimated_weight_kg: Optional[float] = Field(
        default=None,
        ge=0,
        description="Weight in kilograms ONLY if explicitly stated or mathematically derived from explicit user-provided values. Never assume or estimate."
    )
    quantity: Optional[str] = Field(
        default=None,
        description="Quantity description (e.g. '10 sacks', '2 boxes', '1 sofa set')."
    )

    # Logistics & dispatch preferences
    vehicle_type: VehicleType = Field(
        default=VehicleType.UNSPECIFIED,
        description="Vehicle preferred or recommended for the cargo."
    )
    pickup_time: Optional[str] = Field(
        default=None,
        description="Requested dispatch timing (e.g. 'immediate', 'today 3:00 PM', 'tomorrow morning')."
    )
    contact_phone: Optional[str] = Field(
        default=None,
        description="Sri Lankan contact phone number (e.g. '0771234567' or '+94771234567')."
    )
    special_instructions: Optional[str] = Field(
        default=None,
        description="Special requirements (e.g. 'need 2 helpers for loading', 'keep dry/rain cover required')."
    )

    # Extraction & Conversational metadata
    detected_language: SupportedLanguage = Field(
        default=SupportedLanguage.ENGLISH,
        description="Language detected from input: 'si' (Sinhala), 'ta' (Tamil), or 'en' (English)."
    )
    is_complete: bool = Field(
        default=False,
        description="True if mandatory fields (pickup_location, dropoff_location, cargo_description) are all provided."
    )
    missing_fields: List[str] = Field(
        default_factory=list,
        description="List of mandatory dispatch fields that are missing or require clarification."
    )
    clarification_message: Optional[str] = Field(
        default=None,
        description="Polite prompt in the detected language requesting the missing dispatch information."
    )
    cleared_fields: List[str] = Field(
        default_factory=list,
        description="List of fields explicitly cleared or removed by the user in a multi-turn conversation."
    )

    @field_validator("contact_phone")
    @classmethod
    def clean_phone_number(cls, v: Optional[str]) -> Optional[str]:
        """Normalize contact phone number."""
        if not v:
            return None
        cleaned = "".join(c for c in v if c.isdigit() or c == "+")
        if cleaned.startswith("0094"):
            cleaned = "+94" + cleaned[4:]
        return cleaned if cleaned else None

    @model_validator(mode="after")
    def validate_completeness(self) -> "CargoRequest":
        """
        Verify mandatory dispatch fields:
        - pickup_location
        - dropoff_location
        - cargo_description
        
        Updates `is_complete` and `missing_fields`.
        """
        missing: List[str] = []
        if not self.pickup_location or not self.pickup_location.strip():
            missing.append("pickup_location")
        if not self.dropoff_location or not self.dropoff_location.strip():
            missing.append("dropoff_location")
        if not self.cargo_description or not self.cargo_description.strip():
            missing.append("cargo_description")

        if missing:
            self.missing_fields = missing
            self.is_complete = False
            # Generate fallback clarification message if model did not supply one
            if not self.clarification_message:
                self.clarification_message = self._default_clarification_message(missing, self.detected_language)
        else:
            self.missing_fields = []
            self.is_complete = True
            self.clarification_message = None

        return self

    @staticmethod
    def _default_clarification_message(missing: List[str], lang: SupportedLanguage) -> str:
        """Fallback polite clarification messages in the user's language."""
        if lang == SupportedLanguage.SINHALA:
            return "කරුණාකර භාණ්ඩ පටවන ස්ථානය, බාන ස්ථානය සහ ප්‍රවාහනය කළ යුතු භාණ්ඩ පිළිබඳ විස්තර ලබා දෙන්න."
        elif lang == SupportedLanguage.TAMIL:
            return "தயவுசெய்து ஏற்றும் இடம், இறக்கும் இடம் மற்றும் கொண்டு செல்ல வேண்டிய பொருட்கள் பற்றிய விபரங்களை வழங்கவும்."
        else:
            fields_str = ", ".join(f.replace("_", " ") for f in missing)
            return f"Please provide the following required details to schedule dispatch: {fields_str}."


class CargoExtractInput(BaseModel):
    """Input payload for cargo extraction service."""
    text: str = Field(
        ...,
        description="User text or transcribed audio input in Sinhala, Tamil, English, or Singlish/Tanglish."
    )
    existing_request: Optional[CargoRequest] = Field(
        default=None,
        description="Optional existing partial CargoRequest from previous turns for multi-turn clarification."
    )
