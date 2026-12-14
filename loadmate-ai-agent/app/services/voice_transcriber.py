"""Local multilingual speech transcription using Whisper through MLX."""

from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Optional, Union

from app.schemas.cargo import SupportedLanguage


DEFAULT_WHISPER_MODEL = "mlx-community/whisper-large-v3-turbo"

# MLX Whisper delegates audio decoding to FFmpeg. imageio-ffmpeg supplies a
# platform-specific binary, so a separate Homebrew installation is optional.
SUPPORTED_AUDIO_SUFFIXES = frozenset(
    {
        ".aac",
        ".aiff",
        ".flac",
        ".m4a",
        ".mp3",
        ".mp4",
        ".mpeg",
        ".mpga",
        ".oga",
        ".ogg",
        ".opus",
        ".wav",
        ".webm",
        ".wma",
    }
)


class VoiceTranscriptionError(Exception):
    """Base class for safe, user-displayable transcription errors."""


class MissingAudioFileError(VoiceTranscriptionError):
    """The supplied audio path does not point to a readable file."""


class UnsupportedAudioFormatError(VoiceTranscriptionError):
    """The audio file extension is not supported by the voice service."""


class EmptyAudioError(VoiceTranscriptionError):
    """The audio file is empty or contains no audio samples."""


class AudioDecodingError(VoiceTranscriptionError):
    """The audio file could not be decoded."""


class EmptyTranscriptionError(VoiceTranscriptionError):
    """Whisper returned no transcript text."""


class UnsupportedLanguageError(VoiceTranscriptionError):
    """Whisper detected a language outside the supported set."""


class TranscriptionError(VoiceTranscriptionError):
    """Whisper could not complete transcription."""


@dataclass(frozen=True)
class VoiceTranscription:
    """Transcript and metadata returned by the local Whisper service."""

    transcript: str
    detected_language: Optional[SupportedLanguage]
    latency_seconds: float
    language_hint: Optional[SupportedLanguage] = None


AudioPath = Union[str, Path]
Decoder = Callable[[Path], Any]
WhisperFunction = Callable[..., Mapping[str, Any]]


def _decode_with_bundled_ffmpeg(path: Path) -> Any:
    """Decode to mono float32 samples at Whisper's 16 kHz input rate."""
    try:
        import imageio_ffmpeg
        import numpy as np

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        raise AudioDecodingError("Audio decoding is unavailable. Install the voice dependencies.") from None

    command = [
        ffmpeg_exe,
        "-nostdin",
        "-v",
        "error",
        "-i",
        str(path),
        "-f",
        "s16le",
        "-ac",
        "1",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "16000",
        "pipe:1",
    ]
    try:
        decoded = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=120,
        )
    except subprocess.TimeoutExpired:
        raise AudioDecodingError("Audio decoding timed out.") from None
    except OSError:
        raise AudioDecodingError("Audio decoding could not be started.") from None

    if decoded.returncode != 0:
        # Do not return decoder stderr; it may contain local paths or other data.
        raise AudioDecodingError("The audio file is corrupt or could not be decoded.")

    samples = np.frombuffer(decoded.stdout, dtype=np.int16)
    if samples.size == 0:
        raise EmptyAudioError("The audio file contains no audio samples.")

    waveform = samples.astype(np.float32) / 32768.0
    if not np.any(waveform):
        raise EmptyAudioError("The audio file contains only silence.")
    return waveform


def _load_whisper_function() -> WhisperFunction:
    try:
        import mlx_whisper
    except Exception:
        raise TranscriptionError("MLX Whisper is unavailable. Install requirements-voice.txt.") from None
    return mlx_whisper.transcribe


def _normalize_language(language: Any) -> SupportedLanguage:
    if isinstance(language, SupportedLanguage):
        normalized = language
    else:
        value = str(language or "").strip().lower()
        aliases = {
            "english": "en",
            "sinhala": "si",
            "sinhalese": "si",
            "tamil": "ta",
        }
        value = aliases.get(value, value)
        try:
            normalized = SupportedLanguage(value)
        except ValueError:
            raise UnsupportedLanguageError("Whisper detected a language this service does not support.") from None

    if normalized not in {
        SupportedLanguage.ENGLISH,
        SupportedLanguage.SINHALA,
        SupportedLanguage.TAMIL,
    }:
        raise UnsupportedLanguageError("Whisper detected a language this service does not support.")
    return normalized


class WhisperTranscriber:
    """Transcribe a local audio file with a multilingual MLX Whisper model.

    ``language`` may be omitted for automatic detection, or set to ``en``,
    ``si``, or ``ta`` (also accepts the corresponding language names).
    Optional callables make the service straightforward to unit test without
    loading MLX, downloading model weights, or decoding real audio.
    """

    def __init__(
        self,
        model: str = DEFAULT_WHISPER_MODEL,
        *,
        whisper_function: Optional[WhisperFunction] = None,
        audio_decoder: Optional[Decoder] = None,
    ) -> None:
        self.model = model
        self._whisper_function = whisper_function
        self._audio_decoder = audio_decoder or _decode_with_bundled_ffmpeg

    def transcribe(
        self,
        audio_file: AudioPath,
        language: Optional[Union[SupportedLanguage, str]] = None,
    ) -> VoiceTranscription:
        """Return an unchanged transcript, detected language, and elapsed time."""
        started_at = time.perf_counter()
        path = Path(audio_file)
        if path.suffix.lower() not in SUPPORTED_AUDIO_SUFFIXES:
            raise UnsupportedAudioFormatError("This audio format is not supported.")
        try:
            if not path.is_file() or path.stat().st_size == 0:
                raise MissingAudioFileError("The audio file is missing or unreadable.")
        except OSError:
            raise MissingAudioFileError("The audio file is missing or unreadable.") from None

        hint: Optional[str] = None
        if language is not None:
            hint = _normalize_language(language).value

        try:
            waveform = self._audio_decoder(path)
        except VoiceTranscriptionError:
            raise
        except Exception:
            raise AudioDecodingError("The audio file is corrupt or could not be decoded.") from None
        try:
            if waveform is None or len(waveform) == 0:
                raise EmptyAudioError("The audio file contains no audio samples.")
        except TypeError:
            raise AudioDecodingError("The audio file could not be decoded.") from None
        whisper_function = self._whisper_function or _load_whisper_function()
        try:
            result = whisper_function(
                waveform,
                path_or_hf_repo=self.model,
                language=hint,
                task="transcribe",
                verbose=False,
            )
        except VoiceTranscriptionError:
            raise
        except Exception:
            # Keep model/library errors safe; do not surface arbitrary messages.
            raise TranscriptionError("Whisper transcription failed.") from None

        transcript = result.get("text") if isinstance(result, Mapping) else None
        if not isinstance(transcript, str) or not transcript.strip():
            raise EmptyTranscriptionError("Whisper returned an empty transcript.")
        # With an explicit hint, Whisper's language field reflects the forced
        # decoding choice and is not independent language detection.
        detected_language = (
            _normalize_language(result.get("language")) if hint is None else None
        )

        return VoiceTranscription(
            transcript=transcript,
            detected_language=detected_language,
            latency_seconds=max(0.0, time.perf_counter() - started_at),
            language_hint=SupportedLanguage(hint) if hint is not None else None,
        )


__all__ = [
    "AudioDecodingError",
    "DEFAULT_WHISPER_MODEL",
    "EmptyAudioError",
    "EmptyTranscriptionError",
    "MissingAudioFileError",
    "SUPPORTED_AUDIO_SUFFIXES",
    "TranscriptionError",
    "UnsupportedAudioFormatError",
    "UnsupportedLanguageError",
    "VoiceTranscription",
    "VoiceTranscriptionError",
    "WhisperTranscriber",
]
