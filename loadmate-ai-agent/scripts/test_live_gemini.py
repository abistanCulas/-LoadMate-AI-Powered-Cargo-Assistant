#!/usr/bin/env python3
"""
Live Integration Test for GeminiCargoExtractor.
Tests live Gemini API extraction across English, Tamil, Tanglish, and Sinhala inputs.

Requirements:
- Valid GEMINI_API_KEY in .env or environment.
- Tests that pickup_location, dropoff_location, cargo_description, and detected_language are extracted.
- Verifies that estimated_weight_kg remains None (anti-hallucination verification).
- Never leaks API keys in output or errors.
"""

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Optional

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv(dotenv_path=PROJECT_ROOT / ".env")

from app.schemas.cargo import CargoRequest, SupportedLanguage
from app.services.gemini_extractor import (
    GeminiCargoExtractor,
    GeminiExtractionError,
    sanitize_secret,
)

# Test inputs required by specification
TEST_CASES = [
    {
        "language_name": "English",
        "input_text": "I need to transport 20 boxes of vegetables from Dambulla to Colombo tomorrow.",
        "expected_language": SupportedLanguage.ENGLISH,
        "pickup_keywords": ["dambulla"],
        "dropoff_keywords": ["colombo"],
    },
    {
        "language_name": "Tamil",
        "input_text": "தம்புள்ளையிலிருந்து கொழும்புக்கு 20 பெட்டி காய்கறிகள் கொண்டு செல்ல வேண்டும்.",
        "expected_language": SupportedLanguage.TAMIL,
        "pickup_keywords": ["தம்புள்ளை", "dambulla"],
        "dropoff_keywords": ["கொழும்பு", "colombo"],
    },
    {
        "language_name": "Tanglish",
        "input_text": "Dambulla la irunthu Colombo ku 20 vegetable boxes kondu poganum.",
        "expected_language": SupportedLanguage.TAMIL,
        "pickup_keywords": ["dambulla"],
        "dropoff_keywords": ["colombo"],
    },
    {
        "language_name": "Sinhala",
        "input_text": "දඹුල්ලේ සිට කොළඹට එළවළු පෙට්ටි 20ක් ප්රවාහනය කරන්න ඕනේ.",
        "expected_language": SupportedLanguage.SINHALA,
        "pickup_keywords": ["දඹුල්ල", "dambulla"],
        "dropoff_keywords": ["කොළඹ", "colombo"],
    },
]


def run_live_tests(
    target_language: Optional[str] = None,
    timeout: Optional[float] = None,
    max_retries: Optional[int] = None,
    max_total_timeout: Optional[float] = None,
) -> bool:
    """
    Run live integration tests against the Gemini API.

    Args:
        target_language: Optional language name to test individually
                         ('English', 'Tamil', 'Tanglish', 'Sinhala') or 'all'.
                         If None or 'all', runs all four languages.
        timeout: Optional per-request API timeout in seconds.
        max_retries: Optional maximum retry attempts for transient errors.
        max_total_timeout: Optional maximum total execution time in seconds.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or not api_key.strip():
        print("=" * 70)
        print("[ERROR] GEMINI_API_KEY is not configured.")
        print("Please add your Gemini API key to .env:")
        print("    GEMINI_API_KEY=AIzaSy...")
        print("Or export it in your shell:")
        print("    export GEMINI_API_KEY=AIzaSy...")
        print("=" * 70)
        return False

    # Filter test cases by selected language if requested
    if target_language and target_language.strip().lower() != "all":
        cleaned_target = target_language.strip().lower()
        test_cases = [
            tc for tc in TEST_CASES
            if tc["language_name"].lower() == cleaned_target
        ]
        if not test_cases:
            valid_langs = ", ".join(tc["language_name"] for tc in TEST_CASES)
            print("=" * 70)
            print(f"[ERROR] Invalid language choice: '{target_language}'")
            print(f"Available language options: {valid_langs}, or 'all'")
            print("=" * 70)
            return False
    else:
        test_cases = TEST_CASES

    try:
        extractor = GeminiCargoExtractor(
            timeout=timeout,
            max_retries=max_retries,
            max_total_timeout=max_total_timeout,
        )
    except Exception as e:
        sanitized = sanitize_secret(str(e), api_key)
        print(f"[FATAL] Failed to initialize GeminiCargoExtractor: {sanitized}")
        return False

    total_tests = len(test_cases)
    print("=" * 70)
    print("LOADMATE GEMINI CARGO EXTRACTOR - LIVE INTEGRATION TEST")
    print(f"API Key: Configured ({len(api_key)} characters, redacted)")
    print(f"Model: {extractor.model}")
    print(f"Request Timeout: {extractor.timeout:.1f}s | Max Retries: {extractor.max_retries} | Max Total Timeout: {extractor.max_total_timeout:.1f}s")
    if target_language and target_language.strip().lower() != "all":
        print(f"Mode: Single Language Test ({test_cases[0]['language_name']})")
    else:
        print(f"Mode: Full Multi-Language Test ({total_tests} languages: English, Tamil, Tanglish, Sinhala)")
    print("=" * 70)

    all_passed = True

    for idx, tc in enumerate(test_cases, 1):
        lang_name = tc["language_name"]
        text = tc["input_text"]
        expected_lang = tc["expected_language"]

        print(f"\n------------------------------------------------------------")
        print(f"TEST {idx}/{total_tests}: {lang_name}")
        print(f'Input: "{text}"')
        print(f"------------------------------------------------------------")

        print(f"[PROGRESS] Sending extraction request to Gemini ({extractor.model})...")
        call_start = time.time()

        try:
            result: CargoRequest = extractor.extract(text, raise_on_error=True)
            call_elapsed = time.time() - call_start
            print(f"[PROGRESS] Received Gemini response in {call_elapsed:.2f}s.")

            # Print the structured CargoRequest JSON for each test
            print("\nStructured CargoRequest JSON:")
            print(result.model_dump_json(indent=2))

            # Verify fields
            checks_passed = True
            print("\nVerification Checks:")

            # Check pickup location
            pickup = (result.pickup_location or "").lower()
            if result.pickup_location and any(k.lower() in pickup for k in tc["pickup_keywords"]):
                print(f"  [PASS] pickup_location: '{result.pickup_location}'")
            else:
                print(f"  [FAIL] pickup_location: '{result.pickup_location}' (expected keywords: {tc['pickup_keywords']})")
                checks_passed = False

            # Check dropoff location
            dropoff = (result.dropoff_location or "").lower()
            if result.dropoff_location and any(k.lower() in dropoff for k in tc["dropoff_keywords"]):
                print(f"  [PASS] dropoff_location: '{result.dropoff_location}'")
            else:
                print(f"  [FAIL] dropoff_location: '{result.dropoff_location}' (expected keywords: {tc['dropoff_keywords']})")
                checks_passed = False

            # Check cargo description
            if result.cargo_description and len(result.cargo_description.strip()) > 0:
                print(f"  [PASS] cargo_description: '{result.cargo_description}'")
            else:
                print(f"  [FAIL] cargo_description is missing or empty")
                checks_passed = False

            # Check detected language
            if result.detected_language == expected_lang:
                print(f"  [PASS] detected_language: '{result.detected_language.value}' (matches expected '{expected_lang.value}')")
            else:
                print(f"  [FAIL] detected_language: '{result.detected_language.value}' (expected '{expected_lang.value}')")
                checks_passed = False

            # Verify that estimated_weight_kg remains null because no weight was provided
            if result.estimated_weight_kg is None:
                print(f"  [PASS] estimated_weight_kg is None (Anti-hallucination verified: no weight assumed)")
            else:
                print(f"  [FAIL] estimated_weight_kg: {result.estimated_weight_kg} (Expected None! Model hallucinated weight)")
                checks_passed = False

            if checks_passed:
                print(f"=> RESULT: [PASS] {lang_name} extraction verified successfully.")
            else:
                print(f"=> RESULT: [FAIL] {lang_name} verification failed.")
                all_passed = False

        except Exception as e:
            call_elapsed = time.time() - call_start
            sanitized = sanitize_secret(str(e), api_key)
            print(f"[PROGRESS] Gemini extraction request failed after {call_elapsed:.2f}s.")

            # Provide specific, clear diagnostic messages for common failure modes
            err_lower = sanitized.lower()
            if "503" in err_lower or "unavailable" in err_lower:
                print(f"  [DIAGNOSTIC] 503 UNAVAILABLE: Model is experiencing high demand. Request was safely bounded and did not hang.")
            elif "504" in err_lower or "deadline" in err_lower:
                print(f"  [DIAGNOSTIC] 504 DEADLINE EXCEEDED: Server-side operation exceeded deadline. Request was safely bounded and did not hang.")
            elif "429" in err_lower or "rate limit" in err_lower:
                print(f"  [DIAGNOSTIC] 429 RATE LIMIT: Request quota or rate limit exceeded.")
            elif "time" in err_lower and "out" in err_lower:
                print(f"  [DIAGNOSTIC] TIMEOUT: Request exceeded timeout limit ({extractor.timeout:.1f}s / {extractor.max_total_timeout:.1f}s limit).")

            print(f"\n[FAIL] Test {idx}/{total_tests} ({lang_name}) encountered an error: {sanitized}")
            print(f"=> RESULT: [FAIL] {lang_name} extraction failed due to error.")
            all_passed = False
            # Continue testing remaining languages even if one fails
            continue

    print("\n" + "=" * 70)
    if all_passed:
        if total_tests == 1:
            print(f"[SUCCESS] Live extraction test for {test_cases[0]['language_name']} passed!")
        else:
            print("[SUCCESS] All live extraction integration tests passed!")
    else:
        if total_tests == 1:
            print(f"[FAILURE] Live extraction test for {test_cases[0]['language_name']} failed. See details above.")
        else:
            print("[FAILURE] Some live extraction tests failed. See details above.")
    print("=" * 70)

    return all_passed


def parse_arguments() -> argparse.Namespace:
    """Parse command line arguments for live Gemini integration tests."""
    parser = argparse.ArgumentParser(
        description="Live Integration Test for GeminiCargoExtractor against Google Gemini API."
    )
    parser.add_argument(
        "-l",
        "--language",
        dest="language",
        choices=["english", "tamil", "tanglish", "sinhala", "all"],
        type=str.lower,
        default=None,
        help="Select an individual language to test (English, Tamil, Tanglish, Sinhala) or 'all' (default: all).",
    )
    parser.add_argument(
        "language_pos",
        nargs="?",
        choices=["english", "tamil", "tanglish", "sinhala", "all"],
        type=str.lower,
        default=None,
        help="Positional shorthand to select a language (e.g. 'tamil', 'all').",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=None,
        help="Per-request API timeout in seconds (default: 30.0).",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=None,
        help="Maximum retry attempts for transient errors (default: 3).",
    )
    parser.add_argument(
        "--max-total-timeout",
        type=float,
        default=None,
        help="Maximum total execution time across all retries in seconds (default: 60.0).",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_arguments()
    selected = args.language or args.language_pos
    success = run_live_tests(
        target_language=selected,
        timeout=args.timeout,
        max_retries=args.max_retries,
        max_total_timeout=args.max_total_timeout,
    )
    sys.exit(0 if success else 1)
