"""HTTP API for the LoadMate cargo extraction and voice agent."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, File, Form, Request, UploadFile, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ValidationError, field_validator

from app.agent.graph import run_cargo_agent
from app.schemas.cargo import CargoRequest, SupportedLanguage
from app.schemas.order_completion_api import (
    OrderCompletionRequest,
    OrderCompletionResponse,
)
from app.schemas.order_draft import OrderDraft
from app.services.order_completion import OrderCompletionService
from app.services.order_readiness import validate_order_readiness
from app.services.voice_agent import run_voice_cargo_agent
from app.services.voice_transcriber import (
    SUPPORTED_AUDIO_SUFFIXES,
    VoiceTranscriptionError,
)


MAX_AUDIO_BYTES = 25 * 1024 * 1024


class TextRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=20_000)
    existing_request: Optional[CargoRequest] = None

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text must not be blank")
        return value


class AgentResponse(BaseModel):
    cargo_request: Optional[CargoRequest] = None
    transcription: Optional[str] = None
    detected_language: Optional[SupportedLanguage] = None
    missing_fields: list[str] = Field(default_factory=list)
    clarification_message: Optional[str] = None
    is_complete: bool = False
    next_action: Optional[str] = None
    error: Optional[str] = None


app = FastAPI(
    title="LoadMate AI Agent API",
    version="1.0.0",
    description="Text and voice cargo request extraction API.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)
order_completion_service = OrderCompletionService()


@app.exception_handler(RequestValidationError)
async def request_validation_error(_request: Request, exc: RequestValidationError):
    if _request.url.path == "/api/v1/ai/order-completion":
        errors = [
            f"{' -> '.join(str(part) for part in error.get('loc', ()))}: {error.get('msg', 'invalid value')}"
            for error in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "updated_order_draft": None,
                "missing_fields": [],
                "validation_errors": errors,
                "is_ready": False,
                "next_question": None,
                "detected_language": None,
                "error": "Request validation failed.",
            },
        )

    fields = [" -> ".join(str(part) for part in error.get("loc", ())) for error in exc.errors()]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "cargo_request": None,
            "detected_language": None,
            "missing_fields": fields,
            "clarification_message": None,
            "is_complete": False,
            "next_action": "error",
            "error": "Request validation failed.",
        },
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "loadmate-ai-agent"}


def _response_from_state(
    state: dict[str, Any],
    detected_language: Any = None,
    transcription: Optional[str] = None,
) -> AgentResponse:
    cargo_request = state.get("cargo_request")
    language = (
        state.get("detected_language")
        or detected_language
        or (cargo_request.detected_language if isinstance(cargo_request, CargoRequest) else None)
    )
    return AgentResponse(
        cargo_request=cargo_request,
        transcription=transcription,
        detected_language=language,
        missing_fields=state.get("missing_fields") or (
            cargo_request.missing_fields if isinstance(cargo_request, CargoRequest) else []
        ),
        clarification_message=state.get("clarification_message") or (
            cargo_request.clarification_message if isinstance(cargo_request, CargoRequest) else None
        ),
        is_complete=bool(state.get("is_complete", getattr(cargo_request, "is_complete", False))),
        next_action=state.get("next_action"),
        error=state.get("error"),
    )


def _agent_error(message: str, status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "cargo_request": None,
            "detected_language": None,
            "missing_fields": [],
            "clarification_message": None,
            "is_complete": False,
            "next_action": "error",
            "error": message,
        },
    )


@app.post("/api/v1/ai/text-request", response_model=AgentResponse)
def text_request(payload: TextRequest):
    try:
        state = run_cargo_agent(
            payload.text,
            existing_request=payload.existing_request,
        )
        return _response_from_state(state)
    except Exception:
        # Avoid returning provider exception details, which can contain credentials.
        return _agent_error("The cargo agent could not process this request.")


@app.post("/api/v1/ai/voice-request", response_model=AgentResponse)
async def voice_request(
    audio: UploadFile = File(...),
    language_hint: Optional[SupportedLanguage] = Form(default=None),
    existing_request: Optional[str] = Form(default=None),
):
    suffix = Path(audio.filename or "").suffix.lower()
    if suffix not in SUPPORTED_AUDIO_SUFFIXES:
        return _agent_error(
            "Unsupported audio format.",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

    parsed_request = None
    if existing_request:
        try:
            parsed_request = CargoRequest.model_validate(json.loads(existing_request))
        except (json.JSONDecodeError, ValidationError, TypeError):
            return _agent_error(
                "existing_request must be valid CargoRequest JSON.",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

    contents = await audio.read(MAX_AUDIO_BYTES + 1)
    if not contents:
        return _agent_error("Audio upload is empty.", status_code=422)
    if len(contents) > MAX_AUDIO_BYTES:
        return _agent_error("Audio upload exceeds the 25 MiB limit.", status_code=413)

    try:
        with tempfile.NamedTemporaryFile(suffix=suffix) as temporary_audio:
            temporary_audio.write(contents)
            temporary_audio.flush()
            result = run_voice_cargo_agent(
                temporary_audio.name,
                existing_request=parsed_request,
                language_hint=language_hint,
            )
        detected = result.transcription.detected_language or result.transcription.language_hint
        return _response_from_state(
            result.agent_state,
            detected_language=detected,
            transcription=result.transcription.transcript,
        )
    except VoiceTranscriptionError as exc:
        return _agent_error(str(exc), status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
    except Exception:
        # Do not expose model, decoder, or provider exception details to callers.
        return _agent_error("The voice agent could not process this upload.")


@app.post(
    "/api/v1/ai/order-completion",
    response_model=OrderCompletionResponse,
)
def complete_order_conversation(payload: OrderCompletionRequest):
    try:
        result = order_completion_service.complete(
            latest_user_message=payload.message,
            existing_order_draft=payload.existing_order_draft,
            conversation_language=payload.language,
        )
        return OrderCompletionResponse(
            updated_order_draft=result.updated_order_draft,
            missing_fields=result.missing_fields,
            validation_errors=result.validation_errors,
            is_ready=result.is_ready,
            next_question=result.next_question,
            detected_language=result.detected_language,
        )
    except Exception:
        # Provider exception messages can contain sensitive request/config data.
        draft = payload.existing_order_draft or OrderDraft()
        readiness = validate_order_readiness(draft)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "updated_order_draft": draft.model_dump(mode="json"),
                "missing_fields": readiness.missing_fields,
                "validation_errors": readiness.validation_errors,
                "is_ready": False,
                "next_question": None,
                "detected_language": payload.language or draft.language,
                "error": "The order completion service is temporarily unavailable.",
            },
        )
