"""Unit tests for the transcription-to-LangGraph handoff."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from app.agent.state import AgentState
from app.schemas.cargo import CargoRequest, SupportedLanguage
from app.services.voice_agent import run_voice_cargo_agent
from app.services.voice_transcriber import (
    EmptyTranscriptionError,
    TranscriptionError,
    UnsupportedLanguageError,
    VoiceTranscription,
)


class TestVoiceAgent(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.audio_path = Path(self.temp_dir.name) / "dispatch.wav"
        self.audio_path.write_bytes(b"audio")

    @staticmethod
    def transcription(text="  transport vegetables  ", language=SupportedLanguage.ENGLISH):
        return VoiceTranscription(
            transcript=text,
            detected_language=language,
            latency_seconds=0.42,
        )

    def test_transcript_is_passed_unchanged_to_agent(self):
        transcriber = Mock()
        transcriber.transcribe.return_value = self.transcription()
        expected_state = {"next_action": "clarification"}

        with patch("app.services.voice_agent.run_cargo_agent", return_value=expected_state) as run_agent:
            result = run_voice_cargo_agent(self.audio_path, transcriber=transcriber)

        run_agent.assert_called_once_with(
            "  transport vegetables  ", existing_request=None, extractor=None,
            language_hint=None,
        )
        self.assertIs(result.agent_state, expected_state)
        self.assertEqual(result.transcription.transcript, "  transport vegetables  ")
        transcriber.transcribe.assert_called_once_with(self.audio_path, language=None)

    def test_supported_language_hints_are_forwarded_and_recorded(self):
        cases = (
            ("en", SupportedLanguage.ENGLISH),
            ("ta", SupportedLanguage.TAMIL),
            ("si", SupportedLanguage.SINHALA),
        )
        for hint, expected in cases:
            with self.subTest(language_hint=hint):
                transcriber = Mock()
                transcriber.transcribe.return_value = VoiceTranscription(
                    transcript="hello",
                    detected_language=None,
                    latency_seconds=0.1,
                    language_hint=expected,
                )
                with patch("app.services.voice_agent.run_cargo_agent", return_value={}):
                    result = run_voice_cargo_agent(
                        self.audio_path, transcriber=transcriber, language_hint=hint
                    )
                transcriber.transcribe.assert_called_once_with(
                    self.audio_path, language=hint
                )
                self.assertIsNone(result.transcription.detected_language)
                self.assertEqual(result.transcription.language_hint, expected)

    def test_unsupported_language_hint_is_rejected(self):
        transcriber = Mock()
        transcriber.transcribe.side_effect = UnsupportedLanguageError("unsupported")
        with patch("app.services.voice_agent.run_cargo_agent") as run_agent:
            with self.assertRaises(UnsupportedLanguageError):
                run_voice_cargo_agent(
                    self.audio_path, transcriber=transcriber, language_hint="fr"
                )
        transcriber.transcribe.assert_called_once_with(
            self.audio_path, language="fr"
        )
        run_agent.assert_not_called()

    def test_existing_request_and_extractor_are_forwarded(self):
        transcriber = Mock()
        transcriber.transcribe.return_value = self.transcription(
            "Send them to Colombo, 20 boxes.", SupportedLanguage.ENGLISH
        )
        existing = CargoRequest(
            pickup_location="Dambulla",
            cargo_description="vegetables",
            detected_language=SupportedLanguage.ENGLISH,
        )
        extractor = Mock()

        with patch("app.services.voice_agent.run_cargo_agent", return_value={}) as run_agent:
            run_voice_cargo_agent(
                self.audio_path,
                existing_request=existing,
                transcriber=transcriber,
                extractor=extractor,
            )

        run_agent.assert_called_once_with(
            "Send them to Colombo, 20 boxes.",
            existing_request=existing,
            extractor=extractor,
            language_hint=None,
        )

    def test_language_hint_is_propagated_separately_from_detection(self):
        transcriber = Mock()
        transcriber.transcribe.return_value = VoiceTranscription(
            transcript="ગુજરાતી લખાણ",
            detected_language=None,
            latency_seconds=0.2,
            language_hint=SupportedLanguage.SINHALA,
        )
        expected_state = {
            "detected_language": SupportedLanguage.TAMIL,
            "language_hint": SupportedLanguage.SINHALA,
            "next_action": "clarification",
        }
        with patch(
            "app.services.voice_agent.run_cargo_agent", return_value=expected_state
        ) as run_agent:
            result = run_voice_cargo_agent(
                self.audio_path, transcriber=transcriber, language_hint="si"
            )

        run_agent.assert_called_once_with(
            "ગુજરાતી લખાણ",
            existing_request=None,
            extractor=None,
            language_hint=SupportedLanguage.SINHALA,
        )
        self.assertIsNone(result.transcription.detected_language)
        self.assertEqual(result.agent_state["detected_language"], SupportedLanguage.TAMIL)
        self.assertEqual(result.agent_state["language_hint"], SupportedLanguage.SINHALA)

    def test_transcription_failure_does_not_invoke_agent(self):
        transcriber = Mock()
        transcriber.transcribe.side_effect = TranscriptionError("safe failure")
        with patch("app.services.voice_agent.run_cargo_agent") as run_agent:
            with self.assertRaises(TranscriptionError):
                run_voice_cargo_agent(self.audio_path, transcriber=transcriber)
        run_agent.assert_not_called()

    def test_empty_transcript_does_not_invoke_agent(self):
        transcriber = Mock()
        transcriber.transcribe.return_value = self.transcription(" \t\n ")
        with patch("app.services.voice_agent.run_cargo_agent") as run_agent:
            with self.assertRaises(EmptyTranscriptionError):
                run_voice_cargo_agent(self.audio_path, transcriber=transcriber)
        run_agent.assert_not_called()


if __name__ == "__main__":
    unittest.main()
