"""
Gemini Structured Cargo Extraction Service for LoadMate micro-freight dispatch in Sri Lanka.
Uses the official google-genai SDK and CargoRequest Pydantic schema.
Supports multilingual extraction in Sinhala, Tamil, English, Singlish, and Tanglish.
"""

import concurrent.futures
import json
import logging
import os
import re
import time
from typing import Any, Dict, List, Optional, Union

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
import httpx
import pydantic

from app.schemas.cargo import (
    CargoCategory,
    CargoExtractInput,
    CargoRequest,
    SupportedLanguage,
    VehicleType,
)

# Load environment variables from .env
load_dotenv()

logger = logging.getLogger(__name__)

# Default model ID for Gemini extraction
DEFAULT_GEMINI_MODEL = "gemini-3.1-flash-lite"

# Default timeout and retry configuration
DEFAULT_REQUEST_TIMEOUT_SECONDS = 30.0
DEFAULT_MAX_RETRIES = 3
DEFAULT_MAX_TOTAL_TIMEOUT_SECONDS = 60.0

SYSTEM_INSTRUCTION = """
You are the LoadMate Cargo Extraction AI, specialized in micro-freight dispatch in Sri Lanka.
Your job is to accurately extract structured freight details from user dispatch requests in Sinhala (සිංහල), Tamil (தமிழ்), English, Singlish (Sinhala written in Latin script), or Tanglish (Tamil written in Latin script).

### Key Rules & Guidelines:

1. LANGUAGE DETECTION:
- Identify the language used by the user:
  - Sinhala script or Singlish (e.g. "Peliyagoda idan Kandy walata malu petti 15k geniyanna Dimo battek ona") -> "si"
  - Tamil script or Tanglish (e.g. "Colombo la irunthu Jaffna ku 50 mootai kondu poganum") -> "ta"
  - English -> "en"
- Set `detected_language` to 'si', 'ta', or 'en'.

2. MANDATORY FIELDS FOR DISPATCH COMPLETENESS:
- `pickup_location`: Starting address, town, junction, or landmark in Sri Lanka (e.g. 'Pettah Manning Market', 'Peliyagoda Fish Market', 'Kandy Town', 'Dambulla Dedicated Economic Centre').
- `dropoff_location`: Destination address, town, junction, or landmark in Sri Lanka (e.g. 'Kadawatha Junction', 'Negombo Beach Road', 'Galle Fort').
- `cargo_description`: What goods or cargo need to be transported (e.g. '20 sacks of fresh carrots', '15 boxes of fish', 'double-door refrigerator', '50 bags of cement').

3. OPTIONAL FIELDS:
- `cargo_category`: Choose the best matching category from:
  - 'agricultural_produce': vegetables, fruits, coconut, paddy, tea leaves, fish, spices, flowers.
  - 'building_materials': cement, sand, bricks, timber, tiles, paint, iron bars, metal rods.
  - 'furniture_appliances': sofa, refrigerator, washing machine, bed, almirah, television, oven.
  - 'commercial_parcels': cartons, garment rolls, wholesale merchandise, retail hardware boxes.
  - 'general': mixed, uncategorized, or general cargo.
- `estimated_weight_kg`: Numerical weight in kilograms ONLY if explicitly stated by the user (e.g. '500kg', '1.5 tons' = 1500.0) or mathematically derivable from explicit user-provided numbers (e.g. '10 bags, 25kg each' = 250.0).
  STRICT WEIGHT RESTRICTION:
  - NEVER assume standard bag weights or typical cargo weights (e.g. NEVER assume a bag of cement is 50kg, a sack of rice is 50kg/25kg, or a bag of fertilizer is 50kg).
  - NEVER guess, approximate, or estimate weight without explicit numbers provided by the user.
  - If the user mentions goods, sacks, boxes, or parcels without explicit weight numbers, leave `estimated_weight_kg` as null.
- `quantity`: Quantity description (e.g. '20 sacks', '15 boxes', '1 sofa set').
- `vehicle_type`: Recommend or extract preferred Sri Lankan micro-freight vehicle:
  - 'three_wheeler': Three-wheeler / Tuk-tuk / ත්‍රිරෝද රථ / ஆட்டோ (small parcels, boxes, luggage, under 300-500kg).
  - 'dimo_batta': Tata Ace / Dimo Batta / ඩිමෝ බට්ටා / டிமோ பட்டா (vegetable sacks, market produce, medium loads up to 1000kg).
  - 'light_lorry': 10-14ft lorry / 1.5 - 3.5 ton light truck (bulk goods, house moving, hardware, construction materials).
  - 'heavy_lorry': Heavy commercial lorry (over 3.5 tons, industrial loads).
  - 'unspecified': If no vehicle preference is mentioned or implied.
- `pickup_time`: Dispatch timing (e.g. 'immediate', 'today at 3 PM', 'tomorrow 8 AM').
- `contact_phone`: Sri Lankan phone number (e.g. '0771234567').
- `special_instructions`: Any handling or logistics notes (e.g. 'needs tarpaulin rain cover', 'need 2 helpers for loading', 'fragile glass').

4. ANTI-HALLUCINATION REQUIREMENT (STRICT):
- NEVER invent, assume, or hallucinate missing locations, quantities, weights, dates, phone numbers, or special instructions.
- WEIGHT ESTIMATION RESTRICTIONS:
  - Only extract `estimated_weight_kg` when explicitly stated or mathematically derivable from explicit user-provided numbers (e.g. quantity multiplied by explicitly stated unit weight).
  - NEVER assume standard bag weights, standard package weights, or typical cargo weights (e.g. DO NOT assume cement is 50kg/bag or rice is 50kg/bag).
  - If the user says "50 bags of cement" without explicitly specifying the weight per bag or total weight, set `estimated_weight_kg` to null.
- If a field is not provided or explicitly deducible from user-provided values, leave it as null (or default enum).

5. COMPLETENESS & CLARIFICATION:
- A request is complete (`is_complete` = true) ONLY IF `pickup_location`, `dropoff_location`, and `cargo_description` are all provided.
- If any mandatory field is missing:
  - Set `is_complete` to false.
  - Set `missing_fields` to the list of missing mandatory fields (e.g. ["dropoff_location"]).
  - Generate a polite, natural `clarification_message` IN THE USER'S DETECTED LANGUAGE asking specifically for the missing details:
    - If Sinhala / Singlish: Ask politely in conversational Sinhala (e.g., "කරුණාකර භාණ්ඩ බාන ස්ථානය (dropoff location) සඳහන් කරන්න.").
    - If Tamil / Tanglish: Ask politely in conversational Tamil (e.g., "தயவுசெய்து பொருட்களை இறக்க வேண்டிய இடத்தை (dropoff location) குறிப்பிடவும்.").
    - If English: Ask politely in English (e.g., "Please provide the dropoff location to complete your dispatch request.").
- If all mandatory fields are present:
  - Set `is_complete` to true.
  - Set `missing_fields` to [].
  - Set `clarification_message` to null.

6. MULTI-TURN CONVERSATIONS:
- When a previous extracted state is provided:
  - Preserve all confirmed details from previous turns unless the user explicitly amends, overrides, or clears them.
  - Integrate new details provided in the latest message.
  - Explicit corrections: When the user amends or corrects a field (e.g., 'Change pickup to Negombo', 'Actually make it 10 boxes instead of 20', 'Change vehicle to light lorry'), update that field with the new value.
  - Explicit field removals/clearances: When the user explicitly asks to remove, clear, or cancel a field (e.g. 'remove special instructions', 'clear the pickup time', 'no vehicle preference', 'remove phone number', 'clear weight'):
    - Add that field name to `cleared_fields` (e.g. ['special_instructions']).
    - Set that field to null (or 'unspecified' for vehicle_type, 'general' for cargo_category).
  - Re-evaluate missing fields and completeness.
"""


# Custom Exceptions
class GeminiExtractionError(Exception):
    """Base exception for Gemini extraction failures."""
    def __init__(self, message: str = ""):
        super().__init__(sanitize_secret(str(message)))


class MissingAPIKeyError(GeminiExtractionError):
    """Raised when GEMINI_API_KEY is missing or unconfigured."""
    pass


class GeminiAPIError(GeminiExtractionError):
    """Raised when the Gemini API returns an error."""
    pass


class InvalidResponseError(GeminiExtractionError):
    """Raised when Gemini returns an invalid, unparseable, or empty response."""
    pass


class GeminiTimeoutError(GeminiExtractionError):
    """Raised when a Gemini API request times out."""
    pass


class GeminiRateLimitError(GeminiAPIError):
    """Raised when Gemini API rate limit (429) is exceeded."""
    pass


class GeminiServiceUnavailableError(GeminiAPIError):
    """Raised when Gemini service is temporarily unavailable (503)."""
    pass


class GeminiDeadlineExceededError(GeminiAPIError):
    """Raised when Gemini service exceeds server deadline (504)."""
    pass


def sanitize_secret(text: str, secret: Optional[str] = None) -> str:
    """
    Sanitize secret API keys or credentials from text, exception messages, and logs.
    Never exposes raw API keys.
    """
    if not text:
        return ""
    sanitized = str(text)

    # 1. Collect candidate secrets to redact
    secrets_to_check: List[str] = []
    if secret and len(secret) > 4:
        secrets_to_check.append(secret)

    for env_var in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        val = os.getenv(env_var)
        if val and len(val) > 4 and val not in secrets_to_check:
            secrets_to_check.append(val)

    # 2. Redact specific secrets and URL-encoded variants
    for sec in secrets_to_check:
        sanitized = sanitized.replace(sec, "[REDACTED]")
        import urllib.parse
        encoded_sec = urllib.parse.quote(sec)
        if encoded_sec != sec:
            sanitized = sanitized.replace(encoded_sec, "[REDACTED]")

    # 3. Redact standard Google / Gemini API key patterns (e.g. AIzaSy...)
    sanitized = re.sub(r"AIza[0-9A-Za-z\-_]{35}", "[REDACTED_API_KEY]", sanitized)

    # 4. Redact URL query parameters (key=..., api_key=..., etc.)
    sanitized = re.sub(r"([?&](?:key|api[_-]?key)=)[^&\s]+", r"\1[REDACTED]", sanitized, flags=re.IGNORECASE)

    # 5. Redact key-value pairs in JSON, headers, or config dicts
    sanitized = re.sub(
        r"""((?:["']?(?:api[_-]?key|x-goog-api-key|secret_key|secret|password|authorization)["']?\s*[:=]\s*["']?))([^"'\s,;{}]+)(["']?)""",
        r"\1[REDACTED]\3",
        sanitized,
        flags=re.IGNORECASE,
    )

    # 6. Redact Bearer tokens
    sanitized = re.sub(r"(Bearer\s+)[A-Za-z0-9_\-\.]+", r"\1[REDACTED]", sanitized, flags=re.IGNORECASE)
    return sanitized


def _clean_json_text(text: str) -> str:
    """Remove markdown code blocks or wrapping quotes from JSON string."""
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def _parse_response_to_cargo_request(
    response: Any,
    api_key: Optional[str] = None,
) -> CargoRequest:
    """
    Parse a Gemini GenerateContentResponse into a validated CargoRequest.
    Handles response.parsed (Pydantic / dict) or response.text (JSON string).
    """
    # 1. Check if google-genai SDK already parsed it into a model or dict
    if hasattr(response, "parsed") and response.parsed is not None:
        if isinstance(response.parsed, CargoRequest):
            return response.parsed
        if isinstance(response.parsed, dict):
            return CargoRequest.model_validate(response.parsed)
        if hasattr(response.parsed, "model_dump"):
            return CargoRequest.model_validate(response.parsed.model_dump())

    # 2. Extract text from candidates or response.text
    text_content = getattr(response, "text", None)
    if not text_content and hasattr(response, "candidates") and response.candidates:
        first_cand = response.candidates[0]
        if hasattr(first_cand, "content") and first_cand.content and first_cand.content.parts:
            text_parts = [
                p.text for p in first_cand.content.parts if hasattr(p, "text") and p.text
            ]
            if text_parts:
                text_content = "".join(text_parts)

    if not text_content:
        raise InvalidResponseError("Gemini response did not contain any text or parsed content.")

    clean_text = _clean_json_text(text_content)
    try:
        return CargoRequest.model_validate_json(clean_text)
    except Exception as e:
        sanitized = sanitize_secret(str(e), api_key)
        raise InvalidResponseError(f"Failed to validate CargoRequest from JSON: {sanitized}") from None


FIELD_DEFAULTS: Dict[str, Any] = {
    "vehicle_type": VehicleType.UNSPECIFIED,
    "cargo_category": CargoCategory.GENERAL,
    "pickup_location": None,
    "dropoff_location": None,
    "cargo_description": None,
    "estimated_weight_kg": None,
    "quantity": None,
    "pickup_time": None,
    "contact_phone": None,
    "special_instructions": None,
}


def detect_cleared_fields(text: str) -> List[str]:
    """
    Detect explicit user intent to remove, clear, or reset previously provided fields.
    Supports English, Sinhala/Singlish, and Tamil/Tanglish phrases.
    """
    if not text:
        return []

    t = text.lower()
    cleared = []

    # 1. Special instructions: "remove special instructions", "clear notes", "no special instructions", "no helpers"
    if (
        re.search(r"\b(remove|clear|delete|cancel|no|drop)\b.*\b(special\s*instructions?|instructions?|notes?|helpers?)\b", t)
        or re.search(r"\b(විශේෂ\s*උපදෙස්|උපදෙස්|සටහන්).*(එපා|අයින්|ඉවත්)\b", t)
        or re.search(r"\b(vishesh|vishesha|upades|notes?|helpers?).*(epa|ain|remove)\b", t)
        or re.search(r"\b(குறிப்பு|உபதேசம்|உதவியாளர்).*(வேண்டாம்|நீக்கு|தேவையில்லை)\b", t)
        or re.search(r"\b(kurippu|kurippugal|instructions?|notes?|helpers?).*(vendam|neekkavum|neekka|thevai\s*illai|thevaiyillai)\b", t)
    ):
        cleared.append("special_instructions")

    # 2. Pickup time: "remove pickup time", "clear time", "cancel pickup time", "no specific time"
    if (
        re.search(r"\b(remove|clear|delete|cancel|no)\b.*\b(pickup\s*time|dispatch\s*time|timing|time)\b", t)
        or re.search(r"\b(වෙලාව|දිනය|time).*(එපා|අයින්|ඉවත්|නැත)\b", t)
        or re.search(r"\b(welawa|time).*(epa|ain|remove|cancel)\b", t)
        or re.search(r"\b(நேரம்|time).*(வேண்டாம்|நீக்கு|தேவையில்லை)\b", t)
        or re.search(r"\b(neram|time).*(vendam|neekkavum|neekka|thevai\s*illai|thevaiyillai)\b", t)
    ):
        cleared.append("pickup_time")

    # 3. Contact phone: "remove phone", "clear contact phone", "delete phone number"
    if (
        re.search(r"\b(remove|clear|delete)\b.*\b(contact\s*phone|phone\s*number|phone|mobile|contact\s*number|number)\b", t)
        or re.search(r"\b(දුරකථන|දුරකතන|phone).*(එපා|අයින්|ඉවත්)\b", t)
        or re.search(r"\b(phone|number).*(epa|ain|remove)\b", t)
        or re.search(r"\b(தொலைபேசி|போன்|phone).*(வேண்டாம்|நீக்கு|தேவையில்லை)\b", t)
        or re.search(r"\b(phone|number|mobile).*(vendam|neekkavum|neekka|thevai\s*illai|thevaiyillai)\b", t)
    ):
        cleared.append("contact_phone")

    # 4. Estimated weight: "remove weight", "clear weight", "don't know weight", "no weight"
    if (
        re.search(r"\b(remove|clear|delete|cancel|no|unknown|don'?t know)\b.*\b(estimated\s*weight|weight|kg)\b", t)
        or re.search(r"\b(බර|weight).*(එපා|අයින්|ඉවත්|දන්නේ\s*නැ|නැත)\b", t)
        or re.search(r"\b(bara|weight).*(epa|ain|remove|danne\s*ne)\b", t)
        or re.search(r"\b(எடை|weight).*(வேண்டாம்|நீக்கு|தெரியாது|தேவையில்லை)\b", t)
        or re.search(r"\b(edai|weight).*(vendam|neekkavum|neekka|theriyathu|thevai\s*illai|thevaiyillai)\b", t)
    ):
        cleared.append("estimated_weight_kg")

    # 5. Quantity: "remove quantity", "clear quantity"
    if (
        re.search(r"\b(remove|clear|delete)\b.*\b(quantity|count)\b", t)
        or re.search(r"\b(ප්‍රමාණය|ගණන).*(එපා|අයින්|ඉවත්)\b", t)
        or re.search(r"\b(alavu|quantity).*(vendam|neekkavum)\b", t)
    ):
        cleared.append("quantity")

    # 6. Vehicle type: "clear vehicle", "remove vehicle", "no vehicle preference", "any vehicle", "vehicle unspecified"
    if (
        re.search(r"\b(remove|clear|reset|no|cancel)\b.*\b(vehicle\s*type|vehicle\s*preference|vehicle|lorry|batta|truck)\b", t)
        or re.search(r"\b(any\s*vehicle|no\s*vehicle\s*preference|vehicle\s*unspecified|no\s*preference)\b", t)
        or re.search(r"\b(ඕනෑම\s*වාහනයක්|වාහනයක්\s*එපා|වාහනය\s*අයින්)\b", t)
        or re.search(r"\b(ona\s*wahanayak|wahane\s*epa|wahane\s*ain)\b", t)
        or re.search(r"\b(எந்த\s*வாகனமும்|வாகனம்\s*வேண்டாம்)\b", t)
        or re.search(r"\b(entha\s*vakanamum|entha\s*vahanamum|vakanam\s*vendam|vahanam\s*vendam)\b", t)
    ):
        cleared.append("vehicle_type")

    # 7. Pickup location: "remove pickup", "clear pickup location", "remove origin"
    # MUST NOT match "pickup time"
    if (
        re.search(r"\b(remove|clear|delete|cancel)\b.*\b(pickup\s*location|pickup\s*address|pickup\s*place|pickup\s*point|origin)\b", t)
        or re.search(r"\b(remove|clear|delete|cancel)\b.*\bpickup\b(?!\s*time)\b", t)
        or re.search(r"\b(පටවන\s*ස්ථානය|pickup\s*location).*(අයින්|ඉවත්)\b", t)
        or re.search(r"\b(pickup|etrum\s*idam).*(vendam|neekkavum|neekka)\b", t)
    ):
        cleared.append("pickup_location")

    # 8. Dropoff location: "remove dropoff", "clear dropoff location", "remove destination"
    # MUST NOT match "dropoff time"
    if (
        re.search(r"\b(remove|clear|delete|cancel)\b.*\b(dropoff\s*location|dropoff\s*address|dropoff\s*place|dropoff\s*point|destination)\b", t)
        or re.search(r"\b(remove|clear|delete|cancel)\b.*\bdropoff\b(?!\s*time)\b", t)
        or re.search(r"\b(බාන\s*ස්ථානය|dropoff\s*location|destination).*(අයින්|ඉවත්)\b", t)
        or re.search(r"\b(dropoff|irakkum\s*idam|destination).*(vendam|neekkavum|neekka)\b", t)
    ):
        cleared.append("dropoff_location")

    # 9. Cargo description: "remove cargo", "clear cargo description", "clear cargo"
    if (
        re.search(r"\b(remove|clear|delete)\b.*\b(cargo\s*description|cargo|goods|items)\b", t)
        or re.search(r"\b(භාණ්ඩ|බඩු|cargo).*(අයින්|ඉවත්)\b", t)
        or re.search(r"\b(porutkal|cargo).*(vendam|neekkavum)\b", t)
    ):
        cleared.append("cargo_description")

    # 10. Cargo category: "reset category", "clear cargo category"
    if re.search(r"\b(remove|clear|reset)\b.*\b(cargo\s*category|category)\b", t):
        cleared.append("cargo_category")

    return cleared


def merge_cargo_requests(
    existing: CargoRequest,
    extracted: CargoRequest,
    cleared_fields: Optional[List[str]] = None,
) -> CargoRequest:
    """
    Safely merges new extracted cargo fields with an existing CargoRequest from prior turns.
    Extracted fields take precedence if provided; existing fields are preserved if extracted is None.
    Allows explicit user corrections and explicit field clearances while preventing accidental erasure.
    Re-validates completeness and missing fields.
    """
    merged_data = existing.model_dump()
    extracted_data = extracted.model_dump(exclude_unset=True)

    # Gather fields explicitly marked to be cleared
    to_clear = set(cleared_fields or [])
    if hasattr(extracted, "cleared_fields") and extracted.cleared_fields:
        to_clear.update(extracted.cleared_fields)

    for field, val in extracted_data.items():
        # Completeness metadata is recomputed automatically
        if field in ("is_complete", "missing_fields", "clarification_message", "cleared_fields"):
            continue

        # If field is in to_clear, ignore extracted value
        if field in to_clear:
            continue

        # For vehicle_type, if extracted is UNSPECIFIED but existing had a specific vehicle, keep existing
        # unless vehicle_type was explicitly cleared
        if field == "vehicle_type":
            if val != VehicleType.UNSPECIFIED:
                merged_data["vehicle_type"] = val
            continue

        # For cargo_category, if extracted is GENERAL but existing had a specific category, keep existing
        # unless cargo_category was explicitly cleared
        if field == "cargo_category":
            if val != CargoCategory.GENERAL:
                merged_data["cargo_category"] = val
            continue

        # For detected_language, prefer latest detected language unless unknown
        if field == "detected_language":
            if val != SupportedLanguage.UNKNOWN:
                merged_data["detected_language"] = val
            continue

        # For all other fields, if extracted provided a non-empty, non-None value, update (explicit correction)
        if val is not None and val != "":
            merged_data[field] = val

    # Apply explicit field clearances
    for field in to_clear:
        if field in FIELD_DEFAULTS:
            merged_data[field] = FIELD_DEFAULTS[field]

    if "cleared_fields" in merged_data:
        merged_data["cleared_fields"] = list(to_clear)

    # Preserve or update clarification message
    if extracted.clarification_message:
        merged_data["clarification_message"] = extracted.clarification_message
    elif not extracted.is_complete and existing.clarification_message:
        merged_data["clarification_message"] = existing.clarification_message

    return CargoRequest.model_validate(merged_data)


class GeminiCargoExtractor:
    """
    Structured Cargo Extraction service using Google Gemini (google-genai SDK).
    Extracts micro-freight dispatch details in Sri Lanka across Sinhala, Tamil,
    English, Singlish, and Tanglish.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        client: Optional[genai.Client] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        max_total_timeout: Optional[float] = None,
    ):
        """
        Initialize the GeminiCargoExtractor.

        Args:
            api_key: Optional Gemini API key. If not provided, reads GEMINI_API_KEY from .env.
            model: Optional Gemini model name (default: 'gemini-3.1-flash-lite').
            client: Optional pre-configured genai.Client instance (used for testing or custom setup).
            timeout: Optional per-request API timeout in seconds (default: 30.0).
            max_retries: Optional maximum retry attempts for transient errors (default: 3).
            max_total_timeout: Optional maximum total execution time across all retries in seconds (default: 60.0).
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model = model or os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
        self.timeout = float(
            timeout
            if timeout is not None
            else os.getenv("GEMINI_TIMEOUT_SECONDS", DEFAULT_REQUEST_TIMEOUT_SECONDS)
        )
        self.max_retries = int(
            max_retries
            if max_retries is not None
            else os.getenv("GEMINI_MAX_RETRIES", DEFAULT_MAX_RETRIES)
        )
        self.max_total_timeout = float(
            max_total_timeout
            if max_total_timeout is not None
            else os.getenv("GEMINI_MAX_TOTAL_TIMEOUT_SECONDS", DEFAULT_MAX_TOTAL_TIMEOUT_SECONDS)
        )
        self._client = client

    def _create_http_options(self) -> types.HttpOptions:
        """Create supported google-genai SDK HttpOptions with timeout and retry configuration."""
        timeout_ms = max(1000, int(self.timeout * 1000))
        retry_options = types.HttpRetryOptions(
            attempts=max(1, self.max_retries),
            initial_delay=1.0,
            max_delay=5.0,
            exp_base=2.0,
            jitter=0.5,
            http_status_codes=[408, 429, 500, 502, 503, 504],
        )
        return types.HttpOptions(
            timeout=timeout_ms,
            retry_options=retry_options,
        )

    @property
    def client(self) -> genai.Client:
        """
        Lazily initialize and return the genai.Client.
        Raises MissingAPIKeyError if GEMINI_API_KEY is not set.
        """
        if self._client is not None:
            return self._client

        # Re-check environment in case set dynamically
        if not self.api_key:
            self.api_key = os.getenv("GEMINI_API_KEY")

        if not self.api_key:
            raise MissingAPIKeyError(
                "GEMINI_API_KEY is not set. Please configure GEMINI_API_KEY in your .env file or environment."
            )

        try:
            http_options = self._create_http_options()
            self._client = genai.Client(api_key=self.api_key, http_options=http_options)
            return self._client
        except Exception as e:
            sanitized = sanitize_secret(str(e), self.api_key)
            raise GeminiExtractionError(f"Failed to initialize Gemini client: {sanitized}") from None

    def __repr__(self) -> str:
        """String representation of extractor that never leaks the API key."""
        configured = bool(self.api_key)
        return f"<GeminiCargoExtractor model={self.model!r} api_key_configured={configured}>"

    def __str__(self) -> str:
        """String representation of extractor that never leaks the API key."""
        return self.__repr__()

    def _create_error_fallback(
        self,
        message: str,
        language: SupportedLanguage = SupportedLanguage.ENGLISH,
        existing_request: Optional[CargoRequest] = None,
    ) -> CargoRequest:
        """Create a safe fallback CargoRequest when errors occur and raise_on_error is False."""
        sanitized_msg = sanitize_secret(message, self.api_key)
        if existing_request is not None:
            updated_data = existing_request.model_dump()
            updated_data["clarification_message"] = sanitized_msg
            return CargoRequest.model_validate(updated_data)

        return CargoRequest(
            detected_language=language,
            is_complete=False,
            missing_fields=["pickup_location", "dropoff_location", "cargo_description"],
            clarification_message=sanitized_msg,
        )

    def extract(
        self,
        input_data: Union[str, CargoExtractInput],
        existing_request: Optional[CargoRequest] = None,
        raise_on_error: bool = True,
    ) -> CargoRequest:
        """
        Extract structured cargo details from user message.

        Args:
            input_data: User text string or CargoExtractInput model.
            existing_request: Optional CargoRequest from prior turns for multi-turn conversations.
            raise_on_error: If True, raises custom exceptions on API/key failures.
                            If False, returns a safe partial CargoRequest with an error clarification message.

        Returns:
            CargoRequest: Structured freight details with completeness and missing fields evaluated.
        """
        # Unpack input data
        if isinstance(input_data, CargoExtractInput):
            text = input_data.text
            if existing_request is None:
                existing_request = input_data.existing_request
        else:
            text = str(input_data)

        # Handle empty input
        if not text or not text.strip():
            if existing_request is not None:
                return existing_request
            return CargoRequest(
                detected_language=SupportedLanguage.ENGLISH,
                is_complete=False,
                missing_fields=["pickup_location", "dropoff_location", "cargo_description"],
                clarification_message="Please provide your pickup location, dropoff location, and cargo description to book dispatch.",
            )

        # Obtain client
        try:
            active_client = self.client
        except MissingAPIKeyError as e:
            sanitized = sanitize_secret(str(e), self.api_key)
            logger.error("Missing Gemini API key: %s", sanitized)
            if raise_on_error:
                raise
            return self._create_error_fallback(
                message="GEMINI_API_KEY is not configured. Please set GEMINI_API_KEY in your environment or .env file.",
                existing_request=existing_request,
            )

        # Prepare extraction prompt
        if existing_request is not None:
            existing_json = existing_request.model_dump_json(
                exclude={"missing_fields", "is_complete", "clarification_message"},
                exclude_none=True,
            )
            prompt = (
                f"You are continuing a multi-turn cargo dispatch conversation in Sri Lanka.\n\n"
                f"Previously extracted cargo details:\n"
                f"{existing_json}\n\n"
                f'User follow-up message: "{text}"\n\n'
                f"Task:\n"
                f"1. Update the cargo request by merging new or corrected details from the follow-up message into the existing details.\n"
                f"2. Keep all existing fields that were not changed, replaced, or explicitly cleared by the user.\n"
                f"3. Strict weight rule: ONLY extract estimated_weight_kg if explicitly stated or mathematically derivable from explicit user-provided values. NEVER assume standard bag weights or typical cargo weights. Leave null if not explicitly provided.\n"
                f"4. If the user explicitly asks to remove, clear, or reset a field (e.g. 'remove special instructions', 'clear time', 'no vehicle preference', 'remove phone'):\n"
                f"   - Add that field name to cleared_fields list.\n"
                f"   - Set that field to null (or 'unspecified' for vehicle_type, 'general' for cargo_category).\n"
                f"5. Detect the language used ('si', 'ta', or 'en').\n"
                f"6. If mandatory fields (pickup_location, dropoff_location, cargo_description) are still missing, provide a polite clarification message in the user's language.\n"
                f"7. Never invent details not specified by the user."
            )
        else:
            prompt = (
                f"Extract Sri Lankan micro-freight cargo dispatch details from the following message:\n\n"
                f'User message: "{text}"\n\n'
                f"Task:\n"
                f"1. Extract pickup_location, dropoff_location, cargo_description, cargo_category, estimated_weight_kg, quantity, vehicle_type, pickup_time, contact_phone, special_instructions.\n"
                f"2. Strict weight rule: ONLY extract estimated_weight_kg if explicitly stated or mathematically derivable from explicit user-provided values. NEVER assume standard bag weights or typical cargo weights. Leave null if not explicitly stated.\n"
                f"3. Detect the language ('si', 'ta', or 'en'). Sinhala/Singlish -> 'si', Tamil/Tanglish -> 'ta', English -> 'en'.\n"
                f"4. If mandatory fields (pickup_location, dropoff_location, cargo_description) are missing, provide a polite clarification message in the user's language.\n"
                f"5. Never invent details not specified by the user."
            )

        http_options = self._create_http_options()
        config = types.GenerateContentConfig(
            temperature=0.0,
            response_mime_type="application/json",
            response_schema=CargoRequest,
            system_instruction=SYSTEM_INSTRUCTION,
            http_options=http_options,
        )

        # Make API call with per-request timeout and maximum total execution time limit
        logger.info(
            "Calling Gemini API [model=%s, timeout=%.1fs, max_retries=%d, max_total_timeout=%.1fs]...",
            self.model,
            self.timeout,
            self.max_retries,
            self.max_total_timeout,
        )
        call_start_time = time.time()

        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(
                    active_client.models.generate_content,
                    model=self.model,
                    contents=prompt,
                    config=config,
                )
                try:
                    response = future.result(timeout=self.max_total_timeout)
                except concurrent.futures.TimeoutError:
                    elapsed = time.time() - call_start_time
                    err_msg = (
                        f"Gemini API request timed out after {elapsed:.1f}s "
                        f"(exceeded maximum total execution limit of {self.max_total_timeout:.1f}s)."
                    )
                    logger.error(err_msg)
                    if raise_on_error:
                        raise GeminiTimeoutError(err_msg) from None
                    return self._create_error_fallback(
                        message="Dispatch service extraction timed out. Please try again.",
                        existing_request=existing_request,
                    )
            elapsed = time.time() - call_start_time
            logger.info("Gemini API call completed successfully in %.2fs", elapsed)
        except errors.APIError as e:
            sanitized = sanitize_secret(str(e), self.api_key)
            logger.error("Gemini API error during extraction: %s", sanitized)
            status_code = getattr(e, "code", None)
            if status_code == 429:
                fallback_msg = "Dispatch service is temporarily unavailable (rate limit exceeded). Please try again shortly."
                exc_class = GeminiRateLimitError
            elif status_code == 503:
                fallback_msg = "Dispatch service is temporarily unavailable due to high model demand. Please try again shortly."
                exc_class = GeminiServiceUnavailableError
            elif status_code == 504:
                fallback_msg = "Dispatch service operation timed out on the server (deadline exceeded). Please try again."
                exc_class = GeminiDeadlineExceededError
            else:
                fallback_msg = "Dispatch service is temporarily unavailable due to an API error. Please try again."
                exc_class = GeminiAPIError

            if raise_on_error:
                raise exc_class(f"Gemini API error: {sanitized}") from None
            return self._create_error_fallback(
                message=fallback_msg,
                existing_request=existing_request,
            )
        except (httpx.TimeoutException, TimeoutError) as e:
            elapsed = time.time() - call_start_time
            sanitized = sanitize_secret(str(e), self.api_key)
            logger.error("Gemini API request timed out after %.1fs: %s", elapsed, sanitized)
            if raise_on_error:
                raise GeminiTimeoutError(f"Extraction request timed out: {sanitized}") from None
            return self._create_error_fallback(
                message="Dispatch service extraction timed out. Please try again.",
                existing_request=existing_request,
            )
        except Exception as e:
            sanitized = sanitize_secret(str(e), self.api_key)
            logger.error("Unexpected error during Gemini API call: %s", sanitized)
            if raise_on_error:
                raise GeminiExtractionError(f"Extraction failed: {sanitized}") from None
            return self._create_error_fallback(
                message="An unexpected error occurred while communicating with the extraction service.",
                existing_request=existing_request,
            )

        # Parse model response
        try:
            extracted_req = _parse_response_to_cargo_request(response, self.api_key)
        except InvalidResponseError as e:
            sanitized = sanitize_secret(str(e), self.api_key)
            logger.error("Invalid response from Gemini: %s", sanitized)
            if raise_on_error:
                raise
            return self._create_error_fallback(
                message="Could not parse dispatch details from the response. Please provide more information.",
                existing_request=existing_request,
            )

        # Perform defensive multi-turn merge if previous request existed
        if existing_request is not None:
            detected_clears = detect_cleared_fields(text)
            return merge_cargo_requests(
                existing=existing_request,
                extracted=extracted_req,
                cleared_fields=detected_clears,
            )

        return extracted_req

    def extract_cargo(
        self,
        input_data: Union[str, CargoExtractInput],
        existing_request: Optional[CargoRequest] = None,
        raise_on_error: bool = True,
    ) -> CargoRequest:
        """Alias for extract()."""
        return self.extract(
            input_data=input_data,
            existing_request=existing_request,
            raise_on_error=raise_on_error,
        )

    def extract_safe(
        self,
        input_data: Union[str, CargoExtractInput],
        existing_request: Optional[CargoRequest] = None,
    ) -> CargoRequest:
        """Extract without raising exceptions; returns partial CargoRequest on failure."""
        return self.extract(
            input_data=input_data,
            existing_request=existing_request,
            raise_on_error=False,
        )


def extract_cargo(
    text: Union[str, CargoExtractInput],
    existing_request: Optional[CargoRequest] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    client: Optional[genai.Client] = None,
    raise_on_error: bool = True,
    timeout: Optional[float] = None,
    max_retries: Optional[int] = None,
    max_total_timeout: Optional[float] = None,
) -> CargoRequest:
    """
    Convenience function to extract structured cargo details using Gemini.

    Args:
        text: User message or CargoExtractInput.
        existing_request: Optional CargoRequest from prior turns.
        api_key: Optional Gemini API key.
        model: Optional Gemini model name.
        client: Optional pre-configured genai.Client.
        raise_on_error: Whether to raise exceptions on failure.
        timeout: Optional per-request timeout in seconds.
        max_retries: Optional max retries for transient errors.
        max_total_timeout: Optional maximum total execution time in seconds.

    Returns:
        CargoRequest: Extracted freight request.
    """
    extractor = GeminiCargoExtractor(
        api_key=api_key,
        model=model,
        client=client,
        timeout=timeout,
        max_retries=max_retries,
        max_total_timeout=max_total_timeout,
    )
    return extractor.extract(
        input_data=text,
        existing_request=existing_request,
        raise_on_error=raise_on_error,
    )
