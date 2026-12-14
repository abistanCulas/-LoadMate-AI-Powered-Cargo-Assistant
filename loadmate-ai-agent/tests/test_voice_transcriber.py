"""Unit tests for local MLX Whisper transcription without model downloads."""

import tempfile
import unittest
from pathlib import Path

from app.schemas.cargo import SupportedLanguage
from app.services.voice_transcriber import (
    AudioDecodingError,
    EmptyAudioError,
    EmptyTranscriptionError,
    MissingAudioFileError,
    TranscriptionError,
    UnsupportedAudioFormatError,
    UnsupportedLanguageError,
    VoiceTranscription,
    WhisperTranscriber,
)


class TestWhisperTranscriber(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.audio_path = Path(self.temp_dir.name) / "sample.wav"
        self.audio_path.write_bytes(b"fake audio container bytes")

    def make_transcriber(self, response=None, whisper_error=None, decoder=None):
        calls = []

        def whisper_function(audio, **kwargs):
            calls.append((audio, kwargs))
            if whisper_error is not None:
                raise whisper_error
            return response or {"text": " transcript ", "language": "en"}

        return (
            WhisperTranscriber(
                whisper_function=whisper_function,
                audio_decoder=decoder or (lambda _path: [0.25, -0.25]),
            ),
            calls,
        )

    def test_supported_languages_and_transcript_metadata(self):
        cases = [
            ("en", SupportedLanguage.ENGLISH),
            ("ta", SupportedLanguage.TAMIL),
            ("si", SupportedLanguage.SINHALA),
        ]
        for language_code, expected in cases:
            with self.subTest(language=language_code):
                transcriber, _ = self.make_transcriber(
                    response={"text": "  verbatim transcript  ", "language": language_code}
                )
                result = transcriber.transcribe(self.audio_path)
                self.assertEqual(result.transcript, "  verbatim transcript  ")
                self.assertEqual(result.detected_language, expected)
                self.assertGreaterEqual(result.latency_seconds, 0)
                self.assertIsInstance(result, VoiceTranscription)

    def test_auto_detection_and_model_options(self):
        transcriber, calls = self.make_transcriber(
            response={"text": "vanakkam", "language": "ta"}
        )
        result = transcriber.transcribe(self.audio_path)
        self.assertEqual(result.detected_language, SupportedLanguage.TAMIL)
        self.assertIsNone(calls[0][1]["language"])
        self.assertEqual(calls[0][1]["task"], "transcribe")
        self.assertFalse(calls[0][1]["verbose"])

    def test_explicit_language_hint_is_normalized(self):
        transcriber, calls = self.make_transcriber(
            response={"text": "test", "language": "ta"}
        )
        result = transcriber.transcribe(self.audio_path, language="Tamil")
        self.assertEqual(calls[0][1]["language"], "ta")
        self.assertIsNone(result.detected_language)
        self.assertEqual(result.language_hint, SupportedLanguage.TAMIL)

    def test_hint_is_not_mislabeled_as_detected_language(self):
        transcriber, calls = self.make_transcriber(
            response={"text": "hello", "language": "ta"}
        )
        result = transcriber.transcribe(self.audio_path, language="en")
        self.assertEqual(calls[0][1]["language"], "en")
        self.assertEqual(result.language_hint, SupportedLanguage.ENGLISH)
        self.assertIsNone(result.detected_language)

    def test_unsupported_language_hint(self):
        transcriber, calls = self.make_transcriber()
        with self.assertRaises(UnsupportedLanguageError):
            transcriber.transcribe(self.audio_path, language="fr")
        self.assertEqual(calls, [])

    def test_common_audio_formats_are_accepted(self):
        for suffix in (".wav", ".mp3", ".m4a", ".flac", ".ogg", ".webm"):
            with self.subTest(suffix=suffix):
                path = Path(self.temp_dir.name) / f"sample{suffix}"
                path.write_bytes(b"nonempty")
                transcriber, _ = self.make_transcriber()
                self.assertEqual(transcriber.transcribe(path).detected_language, SupportedLanguage.ENGLISH)

    def test_missing_file(self):
        transcriber, _ = self.make_transcriber()
        with self.assertRaises(MissingAudioFileError):
            transcriber.transcribe(Path(self.temp_dir.name) / "missing.wav")

    def test_zero_byte_file(self):
        empty = Path(self.temp_dir.name) / "empty.wav"
        empty.touch()
        transcriber, _ = self.make_transcriber()
        with self.assertRaises(MissingAudioFileError):
            transcriber.transcribe(empty)

    def test_unsupported_audio_format(self):
        path = Path(self.temp_dir.name) / "sample.txt"
        path.write_text("not audio")
        transcriber, calls = self.make_transcriber()
        with self.assertRaises(UnsupportedAudioFormatError):
            transcriber.transcribe(path)
        self.assertEqual(calls, [])

    def test_corrupt_audio(self):
        def fail_decode(_path):
            raise AudioDecodingError("safe decode error")

        transcriber, calls = self.make_transcriber(decoder=fail_decode)
        with self.assertRaises(AudioDecodingError):
            transcriber.transcribe(self.audio_path)
        self.assertEqual(calls, [])

    def test_empty_decoded_audio(self):
        transcriber, calls = self.make_transcriber(decoder=lambda _path: [])
        with self.assertRaises(EmptyAudioError):
            transcriber.transcribe(self.audio_path)
        self.assertEqual(calls, [])

    def test_empty_transcript(self):
        transcriber, _ = self.make_transcriber(response={"text": "  ", "language": "en"})
        with self.assertRaises(EmptyTranscriptionError):
            transcriber.transcribe(self.audio_path)

    def test_unsupported_detected_language(self):
        transcriber, _ = self.make_transcriber(response={"text": "bonjour", "language": "fr"})
        with self.assertRaises(UnsupportedLanguageError):
            transcriber.transcribe(self.audio_path)

    def test_transcription_error_does_not_expose_exception_secrets(self):
        secret = "AIzaSy" + "A" * 33
        transcriber, _ = self.make_transcriber(
            whisper_error=RuntimeError(f"remote failed with key {secret}")
        )
        with self.assertRaises(TranscriptionError) as context:
            transcriber.transcribe(self.audio_path)
        self.assertNotIn(secret, str(context.exception))
        self.assertEqual(str(context.exception), "Whisper transcription failed.")


if __name__ == "__main__":
    unittest.main()
