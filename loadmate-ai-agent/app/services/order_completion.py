"""Multilingual conversation service for completing a Backend-ready OrderDraft."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, List, Literal, Optional, Set

from google.genai import types
from pydantic import BaseModel, Field, ValidationError

from app.schemas.order_draft import OrderDraft, OrderLanguage
from app.services.gemini_extractor import (
    DEFAULT_GEMINI_MODEL,
    GeminiCargoExtractor,
    InvalidResponseError,
    sanitize_secret,
)
from app.services.order_readiness import ALLOWED_HANDLING, validate_order_readiness


ExtractableField = Literal[
    "cargo_type",
    "quantity",
    "unit",
    "weight_kg",
    "deadline",
    "handling",
    "pickup_label",
    "dropoff_label",
]


class OrderDraftUpdate(BaseModel):
    """Sparse Gemini output; null means the latest message gave no new value."""

    cargo_type: Optional[str] = None
    quantity: Optional[float] = None
    unit: Optional[str] = None
    weight_kg: Optional[float] = None
    deadline: Optional[datetime] = None
    handling: Optional[List[str]] = None
    pickup_label: Optional[str] = None
    dropoff_label: Optional[str] = None
    detected_language: Optional[OrderLanguage] = None
    explicitly_provided_fields: List[ExtractableField] = Field(default_factory=list)
    explicit_corrections: List[ExtractableField] = Field(default_factory=list)


@dataclass(frozen=True)
class OrderCompletionResult:
    updated_order_draft: OrderDraft
    missing_fields: List[str]
    validation_errors: List[str]
    is_ready: bool
    next_question: Optional[str]
    detected_language: OrderLanguage


ORDER_COMPLETION_INSTRUCTION = """You extract a sparse update for a LoadMate freight OrderDraft in Sri Lanka.
Understand English, Tamil, Sinhala, Singlish, and Tanglish. Return only the requested JSON schema.

Rules:
- Extract only facts stated by the farmer in the latest message. Null/empty means no update.
- Never guess cargo type, quantity, unit, weight, deadline, or any other value.
- Weight may be calculated only from explicit quantity and explicit per-item weight in the message; never assume standard package weights.
- Do not interpret a pickup/dispatch time as a delivery deadline. Extract deadline only when the user clearly gives a delivery deadline. If its date/time is ambiguous, leave it null.
- Extract pickup_label and dropoff_label only when stated. Never create latitude or longitude; coordinates are chosen/confirmed separately through the map workflow.
- handling may contain only these exact supported values: perishable, covered, dry, fragile, refrigerated. Do not infer a handling requirement from cargo type.
- explicitly_provided_fields must list only fields whose returned values are stated or explicitly derivable from the latest message.
- explicit_corrections must list a field only when the farmer clearly corrects/replaces a previously confirmed value (for example, "actually", "change", "instead", or an unambiguous correction). Merely repeating a field is not a correction.
- Detect the latest message language as en, si, or ta. For Singlish use si; for Tanglish use ta.
- Existing values are context only. Do not mark them as updates unless the latest message supplies them.
"""


QUESTION_ORDER = (
    "cargo_type",
    "quantity",
    "unit",
    "weight_kg",
    "deadline",
    "pickup_label",
    "dropoff_label",
    "pickup_latitude",
    "pickup_longitude",
    "dropoff_latitude",
    "dropoff_longitude",
    "handling",
)

QUESTIONS = {
    "en": {
        "cargo_type": "What type of cargo would you like to transport?",
        "quantity": "How much cargo is there?",
        "unit": "What unit should I use for that quantity, such as bags or crates?",
        "weight_kg": "What is the total cargo weight in kilograms? I won’t estimate it.",
        "deadline": "What is the delivery deadline? Please include the date and time.",
        "pickup_label": "Where should the cargo be picked up?",
        "pickup_map": "Please select or confirm the pickup point on the map.",
        "dropoff_label": "Where should the cargo be delivered?",
        "dropoff_map": "Please select or confirm the drop-off point on the map.",
        "handling": "Which handling requirement applies: perishable, covered, dry, fragile, or refrigerated?",
    },
    "ta": {
        "cargo_type": "எந்த வகையான சரக்கை எடுத்துச் செல்ல வேண்டும்?",
        "quantity": "சரக்கின் அளவு எவ்வளவு?",
        "unit": "அந்த அளவுக்கான அலகு என்ன? உதாரணமாக மூட்டைகள் அல்லது பெட்டிகள்.",
        "weight_kg": "சரக்கின் மொத்த எடை எத்தனை கிலோகிராம்? நான் எடையை ஊகிக்க மாட்டேன்.",
        "deadline": "சரக்கை எப்போது சேர்க்க வேண்டும்? தேதி மற்றும் நேரத்தைக் குறிப்பிடவும்.",
        "pickup_label": "சரக்கை எங்கிருந்து ஏற்ற வேண்டும்?",
        "pickup_map": "வரைபடத்தில் ஏற்றும் இடத்தைத் தேர்ந்தெடுத்து உறுதிப்படுத்தவும்.",
        "dropoff_label": "சரக்கை எங்கு சேர்க்க வேண்டும்?",
        "dropoff_map": "வரைபடத்தில் இறக்கும் இடத்தைத் தேர்ந்தெடுத்து உறுதிப்படுத்தவும்.",
        "handling": "எந்த கையாளும் தேவை பொருந்தும்: அழுகக்கூடியது, மூடப்பட்டது, உலர்ந்தது, உடையக்கூடியது அல்லது குளிரூட்டப்பட்டது?",
    },
    "si": {
        "cargo_type": "ප්‍රවාහනය කළ යුතු භාණ්ඩ වර්ගය කුමක්ද?",
        "quantity": "භාණ්ඩ ප්‍රමාණය කොපමණද?",
        "unit": "එම ප්‍රමාණයේ ඒකකය කුමක්ද? උදාහරණයක් ලෙස, මළු හෝ පෙට්ටි.",
        "weight_kg": "භාණ්ඩවල මුළු බර කිලෝග්‍රෑම් කීයක්ද? මම බර අනුමාන කරන්නේ නැහැ.",
        "deadline": "භාණ්ඩ ලබා දිය යුතු අවසන් දිනය සහ වේලාව කුමක්ද?",
        "pickup_label": "භාණ්ඩ පටවා ගත යුත්තේ කොතැනින්ද?",
        "pickup_map": "කරුණාකර සිතියමේ පටවන ස්ථානය තෝරා තහවුරු කරන්න.",
        "dropoff_label": "භාණ්ඩ ලබා දිය යුත්තේ කොතැනටද?",
        "dropoff_map": "කරුණාකර සිතියමේ බාන ස්ථානය තෝරා තහවුරු කරන්න.",
        "handling": "අදාළ හැසිරවීමේ අවශ්‍යතාව කුමක්ද: ඉක්මනින් නරක් වන, ආවරණය කළ, වියළි, බිඳෙනසුලු, හෝ ශීතකරණය කළ?",
    },
}


def _parse_update(response: Any, api_key: Optional[str]) -> OrderDraftUpdate:
    parsed = getattr(response, "parsed", None)
    try:
        if isinstance(parsed, OrderDraftUpdate):
            return parsed
        if isinstance(parsed, dict):
            return OrderDraftUpdate.model_validate(parsed)
        if parsed is not None and hasattr(parsed, "model_dump"):
            return OrderDraftUpdate.model_validate(parsed.model_dump())

        text = getattr(response, "text", None)
        if not text:
            raise ValueError("Empty structured response")
        clean = text.strip()
        if clean.startswith("```"):
            lines = clean.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            clean = "\n".join(lines).strip()
        return OrderDraftUpdate.model_validate_json(clean)
    except (ValidationError, ValueError, TypeError) as exc:
        safe_message = sanitize_secret(str(exc), api_key)
        raise InvalidResponseError(f"Gemini returned an invalid order draft update: {safe_message}") from None


def _localized_question(
    missing_fields: List[str], validation_errors: List[str], language: OrderLanguage
) -> Optional[str]:
    questions = QUESTIONS[language]
    fields_with_errors: Set[str] = {
        error.split(":", 1)[0] for error in validation_errors if ":" in error
    }
    for field in QUESTION_ORDER:
        if field not in missing_fields and field not in fields_with_errors:
            continue
        if field == "pickup_latitude" or field == "pickup_longitude":
            return questions["pickup_map"]
        if field == "dropoff_latitude" or field == "dropoff_longitude":
            return questions["dropoff_map"]
        if field in questions:
            return questions[field]
    return None


class OrderCompletionService:
    """Use Gemini to merge explicit conversational facts into an OrderDraft."""

    def __init__(self, extractor: Optional[GeminiCargoExtractor] = None):
        self.extractor = extractor or GeminiCargoExtractor()

    def complete(
        self,
        latest_user_message: str,
        existing_order_draft: Optional[OrderDraft] = None,
        conversation_language: Optional[OrderLanguage] = None,
    ) -> OrderCompletionResult:
        if not isinstance(latest_user_message, str) or not latest_user_message.strip():
            raise ValueError("latest_user_message must not be empty")

        existing = existing_order_draft or OrderDraft()
        prompt = (
            "Latest farmer message:\n"
            f"{latest_user_message}\n\n"
            f"Conversation language hint: {conversation_language or 'not provided'}\n"
            "Existing order draft (context only; preserve confirmed values unless explicitly corrected):\n"
            f"{existing.model_dump_json(exclude_none=True)}"
        )
        client = self.extractor.client
        config = types.GenerateContentConfig(
            temperature=0.0,
            response_mime_type="application/json",
            response_schema=OrderDraftUpdate,
            system_instruction=ORDER_COMPLETION_INSTRUCTION,
            http_options=self.extractor._create_http_options(),
        )
        response = client.models.generate_content(
            model=self.extractor.model or DEFAULT_GEMINI_MODEL,
            contents=prompt,
            config=config,
        )
        update = _parse_update(response, self.extractor.api_key)

        detected_language: OrderLanguage = (
            update.detected_language
            or conversation_language
            or existing.language
            or "en"
        )
        corrections = set(update.explicit_corrections)
        provided = set(update.explicitly_provided_fields)
        merged = existing.model_dump(mode="python")
        validation_errors: List[str] = []

        update_values = update.model_dump(
            mode="python",
            exclude_none=True,
            exclude={"detected_language", "explicitly_provided_fields", "explicit_corrections"},
        )
        for field, value in update_values.items():
            if field not in provided:
                continue
            previous = merged.get(field)
            already_confirmed = previous is not None and previous != "" and previous != []
            if already_confirmed and field not in corrections:
                continue

            if field == "handling":
                if not isinstance(value, list):
                    validation_errors.append("handling: must be a list of supported values")
                    continue
                unsupported = [
                    item
                    for item in value
                    if not isinstance(item, str) or item.strip().lower() not in ALLOWED_HANDLING
                ]
                if unsupported:
                    validation_errors.append(
                        "handling: unsupported values were ignored; use perishable, covered, dry, fragile, or refrigerated"
                    )
                value = [
                    item.strip().lower()
                    for item in value
                    if isinstance(item, str) and item.strip().lower() in ALLOWED_HANDLING
                ]
            elif isinstance(value, str):
                value = value.strip()
                if not value:
                    continue

            merged[field] = value

        # Coordinates are deliberately never extracted. Keep any map-confirmed
        # coordinates from the existing draft and update only the language here.
        merged["language"] = detected_language

        readiness = validate_order_readiness(merged)
        for error in readiness.validation_errors:
            if error not in validation_errors:
                validation_errors.append(error)

        # OrderDraft enforces numeric and coordinate bounds. If a model returns
        # an invalid value, remove only that newly extracted value while still
        # returning the validation error and asking for it again.
        invalid_fields = {error.split(":", 1)[0] for error in validation_errors if ":" in error}
        field_names = set(OrderDraft.model_fields)
        for field in invalid_fields & field_names:
            if field in update_values and merged.get(field) == update_values[field]:
                merged[field] = existing.model_dump(mode="python").get(field)

        updated_draft = OrderDraft.model_validate(merged)
        final_readiness = validate_order_readiness(updated_draft)
        final_errors = list(validation_errors)
        for error in final_readiness.validation_errors:
            if error not in final_errors:
                final_errors.append(error)

        missing_fields = final_readiness.missing_fields
        is_ready = not missing_fields and not final_errors
        next_question = _localized_question(missing_fields, final_errors, detected_language)

        return OrderCompletionResult(
            updated_order_draft=updated_draft,
            missing_fields=missing_fields,
            validation_errors=final_errors,
            is_ready=is_ready,
            next_question=next_question,
            detected_language=detected_language,
        )
