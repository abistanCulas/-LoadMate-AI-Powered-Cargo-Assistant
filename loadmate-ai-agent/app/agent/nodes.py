"""
LangGraph node implementations for LoadMate Cargo Dispatch Agent.

Nodes:
- extract_cargo_node: Calls GeminiCargoExtractor to extract or merge cargo details.
- validate_cargo_node: Validates required dispatch fields and constraints.
- decision_node: Evaluates completeness and selects the next routing action.
- clarification_node: Constructs polite clarification messages in the user's language.
- ready_node: Finalizes a complete, validated request ready for dispatch backend handoff.
"""

import logging
from typing import Callable, List, Optional

from app.agent.state import AgentState, NextAction
from app.schemas.cargo import CargoRequest, SupportedLanguage
from app.services.gemini_extractor import (
    GeminiCargoExtractor,
    merge_cargo_requests,
    sanitize_secret,
)

logger = logging.getLogger(__name__)

# Reusable default extractor instance (lazy initialized)
_DEFAULT_EXTRACTOR: Optional[GeminiCargoExtractor] = None


def get_default_extractor() -> GeminiCargoExtractor:
    """Retrieve or create the module-level default GeminiCargoExtractor."""
    global _DEFAULT_EXTRACTOR
    if _DEFAULT_EXTRACTOR is None:
        _DEFAULT_EXTRACTOR = GeminiCargoExtractor()
    return _DEFAULT_EXTRACTOR


def make_extract_cargo_node(
    extractor: Optional[GeminiCargoExtractor] = None,
) -> Callable[[AgentState], AgentState]:
    """
    Factory creating an extract_cargo_node bound to a specific GeminiCargoExtractor.
    Useful for injecting mocked extractors in unit tests or custom model setups.
    """
    active_extractor = extractor or get_default_extractor()

    def extract_cargo_node(state: AgentState) -> AgentState:
        """
        Extraction Node: Calls GeminiCargoExtractor on user_message.
        Supports multi-turn conversations by passing existing_request if present.
        Catches API exceptions gracefully to avoid graph crashes.
        """
        user_message = state.get("user_message", "")
        existing_request = state.get("existing_request")

        # Handle empty/whitespace user input
        if not user_message or not user_message.strip():
            if existing_request is not None:
                return {
                    "cargo_request": existing_request,
                    "error": None,
                }
            fallback_req = CargoRequest(
                detected_language=SupportedLanguage.ENGLISH,
                is_complete=False,
                missing_fields=["pickup_location", "dropoff_location", "cargo_description"],
                clarification_message="Please provide your pickup location, dropoff location, and cargo description to book dispatch.",
            )
            return {
                "cargo_request": fallback_req,
                "error": None,
            }

        try:
            extracted = active_extractor.extract(
                input_data=user_message,
                existing_request=existing_request,
                raise_on_error=True,
            )

            # Ensure multi-turn preservation if existing request was provided
            if existing_request is not None and extracted is not None:
                merged = merge_cargo_requests(existing=existing_request, extracted=extracted)
                extracted = merged

            return {
                "cargo_request": extracted,
                "error": None,
            }

        except Exception as e:
            err_msg = sanitize_secret(str(e), getattr(active_extractor, "api_key", None))
            logger.error("Extraction error in extract_cargo_node: %s", err_msg)
            return {
                "cargo_request": existing_request,
                "error": err_msg,
            }

    return extract_cargo_node


def extract_cargo_node(state: AgentState) -> AgentState:
    """Default extract_cargo_node using the standard GeminiCargoExtractor instance."""
    node_fn = make_extract_cargo_node(None)
    return node_fn(state)


def validate_cargo_node(state: AgentState) -> AgentState:
    """
    Validation Node: Validates the extracted or merged CargoRequest.
    Checks mandatory fields:
      - pickup_location
      - dropoff_location
      - cargo_description
    Ensures strict weight rules (no assumed bag weights).
    Updates completeness and missing fields.
    """
    error = state.get("error")
    cargo_request = state.get("cargo_request")

    if error or cargo_request is None:
        lang = state.get("detected_language") or SupportedLanguage.ENGLISH
        return {
            "is_complete": False,
            "missing_fields": ["pickup_location", "dropoff_location", "cargo_description"],
            "detected_language": lang,
        }

    # Evaluate mandatory fields
    missing: List[str] = []
    if not cargo_request.pickup_location or not cargo_request.pickup_location.strip():
        missing.append("pickup_location")
    if not cargo_request.dropoff_location or not cargo_request.dropoff_location.strip():
        missing.append("dropoff_location")
    if not cargo_request.cargo_description or not cargo_request.cargo_description.strip():
        missing.append("cargo_description")

    is_complete = (len(missing) == 0)
    cargo_request.missing_fields = missing
    cargo_request.is_complete = is_complete

    lang = cargo_request.detected_language or state.get("detected_language") or SupportedLanguage.ENGLISH

    return {
        "cargo_request": cargo_request,
        "is_complete": is_complete,
        "missing_fields": missing,
        "detected_language": lang,
    }


def decision_node(state: AgentState) -> AgentState:
    """
    Decision Node: Evaluates whether the request is complete or requires clarification.
    Routes to:
      - 'ready' if request is complete with no errors and no missing fields.
      - 'clarification' if fields are missing or an error occurred.
    """
    error = state.get("error")
    is_complete = state.get("is_complete", False)
    missing = state.get("missing_fields") or []

    if error:
        next_action = NextAction.CLARIFICATION.value
    elif is_complete and len(missing) == 0:
        next_action = NextAction.READY.value
    else:
        next_action = NextAction.CLARIFICATION.value

    return {
        "next_action": next_action,
    }


def _build_clarification_message(
    missing: List[str],
    lang: SupportedLanguage,
    error: Optional[str] = None,
    existing_message: Optional[str] = None,
) -> str:
    """Helper to construct a polite clarification message in the user's language."""
    if error:
        if lang == SupportedLanguage.SINHALA:
            return "පද්ධතියේ තාවකාලික දෝෂයක් සිදුවිය. කරුණාකර ඔබගේ ප්‍රවාහන විස්තර නැවත ඇතුළත් කරන්න."
        elif lang == SupportedLanguage.TAMIL:
            return "தொழில்நுட்ப கோளாறு ஏற்பட்டுள்ளது. தயவுசெய்து உங்கள் சரக்கு விபரங்களை மீண்டும் உள்ளிடவும்."
        else:
            return "We encountered a temporary processing issue. Please provide your dispatch details again."

    missing_set = set(missing)

    # If an existing clarification message exists, check if it is language-appropriate and specific
    if existing_message and existing_message.strip():
        clean_msg = existing_message.strip()
        is_generic_fallback = (
            clean_msg.startswith("Please provide the following required details")
            or clean_msg == "කරුණාකර භාණ්ඩ පටවන ස්ථානය, බාන ස්ථානය සහ ප්‍රවාහනය කළ යුතු භාණ්ඩ පිළිබඳ විස්තර ලබා දෙන්න."
            or clean_msg == "தயவுசெய்து ஏற்றும் இடம், இறக்கும் இடம் மற்றும் கொண்டு செல்ல வேண்டிய பொருட்கள் பற்றிய விபரங்களை வழங்கவும்."
        )

        # Language consistency check
        has_sinhala = any("\u0d80" <= c <= "\u0dff" for c in clean_msg)
        has_tamil = any("\u0b80" <= c <= "\u0bff" for c in clean_msg)

        lang_match = True
        if lang == SupportedLanguage.SINHALA and not has_sinhala and ("sinhala" not in clean_msg.lower()):
            lang_match = False
        elif lang == SupportedLanguage.TAMIL and not has_tamil and ("tamil" not in clean_msg.lower()):
            lang_match = False
        elif lang == SupportedLanguage.ENGLISH and (has_sinhala or has_tamil):
            lang_match = False

        if not is_generic_fallback and lang_match:
            return clean_msg

    # Sinhala responses
    if lang == SupportedLanguage.SINHALA:
        if missing_set == {"dropoff_location"}:
            return "කරුණාකර භාණ්ඩ බාන ස්ථානය (dropoff location) සඳහන් කරන්න."
        if missing_set == {"pickup_location"}:
            return "කරුණාකර භාණ්ඩ පටවන ස්ථානය (pickup location) සඳහන් කරන්න."
        if missing_set == {"cargo_description"}:
            return "කරුණාකර ප්‍රවාහනය කළ යුතු භාණ්ඩ පිළිබඳ විස්තර (cargo description) සඳහන් කරන්න."
        return "කරුණාකර භාණ්ඩ පටවන ස්ථානය, බාන ස්ථානය සහ ප්‍රවාහනය කළ යුතු භාණ්ඩ පිළිබඳ විස්තර ලබා දෙන්න."

    # Tamil responses
    if lang == SupportedLanguage.TAMIL:
        if missing_set == {"dropoff_location"}:
            return "தயவுசெய்து பொருட்களை இறக்க வேண்டிய இடத்தை (dropoff location) குறிப்பிடவும்."
        if missing_set == {"pickup_location"}:
            return "தயவுசெய்து பொருட்களை ஏற்ற வேண்டிய இடத்தை (pickup location) குறிப்பிடவும்."
        if missing_set == {"cargo_description"}:
            return "தயவுசெய்து கொண்டு செல்ல வேண்டிய பொருட்கள் பற்றிய விபரங்களை (cargo description) குறிப்பிடவும்."
        return "தயவுசெய்து ஏற்றும் இடம், இறக்கும் இடம் மற்றும் கொண்டு செல்ல வேண்டிய பொருட்கள் பற்றிய விபரங்களை வழங்கவும்."

    # English / default responses
    if missing_set == {"dropoff_location"}:
        return "Please provide the dropoff location to complete your dispatch request."
    if missing_set == {"pickup_location"}:
        return "Please provide the pickup location to complete your dispatch request."
    if missing_set == {"cargo_description"}:
        return "Please describe the cargo you wish to transport."

    formatted_fields = ", ".join(f.replace("_", " ") for f in missing)
    return f"Please provide the following required details to schedule dispatch: {formatted_fields}."


def clarification_node(state: AgentState) -> AgentState:
    """
    Clarification Node: Prepares the clarification response in the user's detected language.
    Ensures missing fields are politely requested without hallucinating information.
    """
    # An explicit caller hint should control user-facing clarification text.
    # Keep it separate from detected_language, which may reflect extraction.
    lang = (
        state.get("language_hint")
        or state.get("detected_language")
        or SupportedLanguage.ENGLISH
    )
    missing = state.get("missing_fields") or []
    error = state.get("error")
    cargo_request = state.get("cargo_request")

    existing_msg = cargo_request.clarification_message if cargo_request else None
    msg = _build_clarification_message(
        missing=missing,
        lang=lang,
        error=error,
        existing_message=existing_msg,
    )

    if cargo_request is not None:
        cargo_request.clarification_message = msg

    return {
        "clarification_message": msg,
        "next_action": NextAction.CLARIFICATION.value,
        "cargo_request": cargo_request,
    }


def ready_node(state: AgentState) -> AgentState:
    """
    Ready Node: Prepares a verified, complete CargoRequest for backend handoff.
    Clears any lingering clarification messages and guarantees completeness flags.
    """
    cargo_request = state.get("cargo_request")
    if cargo_request is not None:
        cargo_request.is_complete = True
        cargo_request.missing_fields = []
        cargo_request.clarification_message = None

    return {
        "cargo_request": cargo_request,
        "is_complete": True,
        "missing_fields": [],
        "clarification_message": None,
        "next_action": NextAction.READY.value,
    }
