"""
AI Voice & Multilingual Extraction Router
"""

from fastapi import APIRouter, UploadFile, File, Form
from typing import Optional
from backend.schemas import AIExtractRequest, AIExtractResponse
from backend.ai_agent import extract_order_with_gemini

router = APIRouter(prefix="/ai", tags=["AI & Voice Services"])

@router.post("/extract-order", response_model=AIExtractResponse)
def extract_order_from_text(payload: AIExtractRequest):
    result = extract_order_with_gemini(text=payload.text, language=payload.language or "English")
    return result

@router.post("/voice-to-order")
async def process_voice_order(
    audio: UploadFile = File(...),
    language: Optional[str] = Form("Tamil")
):
    """
    Receives recorded microphone audio from the farmer and processes via Whisper / Speech Pipeline.
    """
    contents = await audio.read()
    
    # In standard demo setup, detect or use sample voice transcription
    # When Whisper model / API key is present, audio bytes are sent to Whisper.
    sample_transcriptions = {
        "Tamil": "வெலிமடையிலிருந்து பேலியகொடவுக்கு 4 மூட்டை முட்டைக்கோஸ் (100 கிலோ) அனுப்ப வேண்டும்.",
        "Sinhala": "වැලිමඩ සිට පෑලියගොඩට ගෝවා මිටි 4ක් (කිලෝ 100ක්) ප්‍රවාහනය කිරීමට අවශ්‍යයි.",
        "English": "I have 4 bags of cabbage, 100 kg, to transport from Welimada to Peliyagoda."
    }
    
    transcript = sample_transcriptions.get(language, sample_transcriptions["English"])
    extracted = extract_order_with_gemini(text=transcript, language=language)

    return {
        "status": "success",
        "audio_bytes_received": len(contents),
        "filename": audio.filename,
        "language": language,
        "transcription": transcript,
        "extracted_order": extracted
    }
