"""
Typed AgentState and action enums for the LoadMate LangGraph Cargo Dispatch Agent.
"""

from enum import Enum
from typing import List, Optional, TypedDict

from app.schemas.cargo import CargoRequest, SupportedLanguage


class NextAction(str, Enum):
    """Next action decisions produced by the agent decision loop."""
    CLARIFICATION = "clarification"
    READY = "ready"
    ERROR = "error"


class AgentState(TypedDict, total=False):
    """
    Typed state container passed between LangGraph nodes during the dispatch decision loop.

    Fields:
        user_message: The latest text or transcribed message from the user.
        existing_request: Optional partial or complete CargoRequest from previous turns.
        cargo_request: Current extracted, merged, and validated CargoRequest instance.
        detected_language: Language detected from user input ('si', 'ta', 'en', 'unknown').
        language_hint: Explicit language supplied by the caller, if any.
        missing_fields: List of mandatory dispatch fields still required.
        clarification_message: Polite prompt in user's language requesting missing information.
        is_complete: Boolean indicating whether mandatory fields (pickup, dropoff, cargo) are present.
        next_action: The routing decision outcome ('clarification', 'ready', 'error').
        error: Error description if an extraction or processing failure occurred, else None.
    """
    user_message: str
    existing_request: Optional[CargoRequest]
    cargo_request: Optional[CargoRequest]
    detected_language: Optional[SupportedLanguage]
    language_hint: Optional[SupportedLanguage]
    missing_fields: List[str]
    clarification_message: Optional[str]
    is_complete: bool
    next_action: Optional[str]
    error: Optional[str]


def create_initial_state(
    user_message: str,
    existing_request: Optional[CargoRequest] = None,
    language_hint: Optional[SupportedLanguage] = None,
) -> AgentState:
    """
    Helper to initialize a clean AgentState dict for the dispatch loop.

    Args:
        user_message: The raw user message string.
        existing_request: Optional CargoRequest from prior turns.

    Returns:
        AgentState: Initialized state dictionary.
    """
    if existing_request is not None:
        detected = existing_request.detected_language or SupportedLanguage.ENGLISH
        missing = list(existing_request.missing_fields)
        complete = existing_request.is_complete
        clarification = existing_request.clarification_message
    else:
        detected = SupportedLanguage.ENGLISH
        missing = ["pickup_location", "dropoff_location", "cargo_description"]
        complete = False
        clarification = None

    return {
        "user_message": user_message,
        "existing_request": existing_request,
        "cargo_request": existing_request,
        "detected_language": detected,
        "language_hint": language_hint,
        "missing_fields": missing,
        "clarification_message": clarification,
        "is_complete": complete,
        "next_action": None,
        "error": None,
    }
