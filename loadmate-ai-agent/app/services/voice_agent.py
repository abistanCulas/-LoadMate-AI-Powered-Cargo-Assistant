"""Voice-to-cargo-agent orchestration kept separate from the LangGraph code."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Union

from app.agent.graph import run_cargo_agent
from app.agent.state import AgentState
from app.schemas.cargo import CargoRequest, SupportedLanguage
from app.services.gemini_extractor import GeminiCargoExtractor
from app.services.voice_transcriber import (
    AudioPath,
    EmptyTranscriptionError,
    VoiceTranscription,
    WhisperTranscriber,
)


@dataclass(frozen=True)
class VoiceAgentResult:
    """Voice transcription metadata together with the existing agent result."""

    transcription: VoiceTranscription
    agent_state: AgentState


def run_voice_cargo_agent(
    audio_file: AudioPath,
    existing_request: Optional[CargoRequest] = None,
    *,
    transcriber: Optional[WhisperTranscriber] = None,
    extractor: Optional[GeminiCargoExtractor] = None,
    language_hint: Optional[Union[SupportedLanguage, str]] = None,
) -> VoiceAgentResult:
    """Transcribe audio, then pass the exact transcript to the existing agent.

    If transcription fails or produces only whitespace, the cargo agent is not
    invoked. The transcript itself is never stripped or rewritten.
    """
    active_transcriber = transcriber or WhisperTranscriber()
    transcription = active_transcriber.transcribe(audio_file, language=language_hint)
    if not transcription.transcript.strip():
        raise EmptyTranscriptionError("Whisper returned an empty transcript.")

    supplied_hint = transcription.language_hint
    if supplied_hint is None and language_hint is not None:
        supplied_hint = SupportedLanguage(language_hint)

    state = run_cargo_agent(
        transcription.transcript,
        existing_request=existing_request,
        extractor=extractor,
        language_hint=supplied_hint,
    )
    return VoiceAgentResult(transcription=transcription, agent_state=state)


__all__ = ["VoiceAgentResult", "run_voice_cargo_agent"]
