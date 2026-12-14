#!/usr/bin/env python3
"""Live Stage 2 integration checks for the Gemini backed cargo agent.

Requires GEMINI_API_KEY in the environment or project .env. API keys are never
printed; exception text is sanitized before it is displayed.
"""

import json
import os
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv

load_dotenv(PROJECT_ROOT / ".env")

from app.agent import create_cargo_agent, create_initial_state
from app.schemas.cargo import CargoRequest, SupportedLanguage
from app.services.gemini_extractor import GeminiCargoExtractor, sanitize_secret


SCENARIOS = [
    {
        "name": "A. Complete English request",
        "message": "Transport 20 boxes of vegetables from Dambulla to Colombo tomorrow.",
        "language": SupportedLanguage.ENGLISH,
        "pickup": ("dambulla",),
        "dropoff": ("colombo",),
        "cargo_terms": ("vegetable",),
        "quantity_terms": ("20", "box"),
        "action": "ready",
    },
    {
        "name": "B. Incomplete Tamil request",
        "message": "தம்புள்ளையிலிருந்து காய்கறிகள் கொண்டு செல்ல வேண்டும்.",
        "language": SupportedLanguage.TAMIL,
        "pickup": ("தம்புள்ளை", "dambulla"),
        "dropoff": (),
        "cargo_terms": ("காய்கற", "vegetable"),
        "quantity_terms": (),
        "action": "clarification",
    },
    {
        "name": "D. Complete Tanglish request",
        "message": "Dambulla la irunthu Colombo ku 20 vegetable boxes kondu poganum.",
        "language": SupportedLanguage.TAMIL,
        "pickup": ("dambulla",),
        "dropoff": ("colombo",),
        "cargo_terms": ("vegetable",),
        "quantity_terms": ("20", "box"),
        "action": "ready",
    },
]


def contains_any(value, terms):
    normalized = (value or "").casefold()
    return any(term.casefold() in normalized for term in terms)


def check(label, ok, details=""):
    print(f"  [{'PASS' if ok else 'FAIL'}] {label}" + (f": {details}" if details else ""))
    return bool(ok)


def main() -> int:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key or not api_key.strip():
        print("[ERROR] No Gemini API key is configured; live scenarios were not run.")
        return 2

    try:
        extractor = GeminiCargoExtractor()
        agent = create_cargo_agent(extractor=extractor)
    except Exception as exc:
        print("[ERROR] Could not initialize live agent: " + sanitize_secret(str(exc), api_key))
        return 2

    print("LOADMATE STAGE 2 LIVE AGENT INTEGRATION")
    print(f"Model: {extractor.model} | API key: configured (redacted)")
    print("Scenarios call the real GeminiCargoExtractor and compiled cargo agent.\n")

    passed = 0
    failed = 0
    final_requests = {}
    scenario_results = []

    for scenario in SCENARIOS:
        print(scenario["name"])
        started = time.monotonic()
        elapsed = 0.0
        try:
            state = agent.invoke(create_initial_state(scenario["message"]))
            request = state.get("cargo_request")
            if not isinstance(request, CargoRequest):
                raise RuntimeError(state.get("error") or "Agent did not return a CargoRequest")
            final_requests[scenario["name"]] = request
            ok = True
            ok &= check("detected language", request.detected_language == scenario["language"], str(request.detected_language.value))
            ok &= check("pickup location", contains_any(request.pickup_location, scenario["pickup"]), str(request.pickup_location))
            if scenario["dropoff"]:
                ok &= check("dropoff location", contains_any(request.dropoff_location, scenario["dropoff"]), str(request.dropoff_location))
            else:
                ok &= check("dropoff remains missing", request.dropoff_location is None or not request.dropoff_location.strip(), str(request.dropoff_location))
            ok &= check("cargo details", contains_any(request.cargo_description, scenario["cargo_terms"]), str(request.cargo_description))
            if scenario["quantity_terms"]:
                ok &= check("quantity details", contains_any(request.quantity, scenario["quantity_terms"]), str(request.quantity))
            if scenario["action"] == "clarification":
                ok &= check("missing fields trigger clarification", state.get("next_action") == "clarification" and not request.is_complete and bool(state.get("clarification_message")), f"action={state.get('next_action')}, missing={state.get('missing_fields')}")
                ok &= check("dropoff listed as missing", "dropoff_location" in (state.get("missing_fields") or []), str(state.get("missing_fields")))
            else:
                ok &= check("complete request routes to ready", state.get("next_action") == "ready" and request.is_complete and not state.get("missing_fields"), f"action={state.get('next_action')}, complete={request.is_complete}")
            ok &= check("no invented weight", request.estimated_weight_kg is None, str(request.estimated_weight_kg))
            elapsed = time.monotonic() - started
            print(f"  Duration: {elapsed:.1f}s")
            print("  CargoRequest JSON:")
            print(request.model_dump_json(indent=2))
            passed += int(ok)
            failed += int(not ok)
            scenario_results.append((scenario["name"], "PASS" if ok else "FAIL", elapsed, ""))
        except Exception as exc:
            failed += 1
            elapsed = time.monotonic() - started
            error = sanitize_secret(str(exc), api_key)
            print("  [FAIL] Scenario error: " + error)
            print(f"  Duration: {elapsed:.1f}s")
            scenario_results.append((scenario["name"], "FAIL", elapsed, error))
        print()

    print("C. Multi-turn conversation")
    started = time.monotonic()
    elapsed = 0.0
    try:
        first_state = agent.invoke(create_initial_state("Transport vegetables from Dambulla."))
        first = first_state.get("cargo_request")
        ok = isinstance(first, CargoRequest)
        if not ok:
            raise RuntimeError(first_state.get("error") or "First turn did not return a CargoRequest")
        ok &= check("first turn requests missing destination", first_state.get("next_action") == "clarification" and not first.is_complete and "dropoff_location" in first_state.get("missing_fields", []), f"action={first_state.get('next_action')}, missing={first_state.get('missing_fields')}")
        second_state = agent.invoke(create_initial_state("Send them to Colombo, 20 boxes.", existing_request=first))
        second = second_state.get("cargo_request")
        if not isinstance(second, CargoRequest):
            raise RuntimeError("Second turn did not return a CargoRequest")
        final_requests["C. Multi-turn conversation"] = second
        ok &= check("preserves pickup", contains_any(second.pickup_location, ("dambulla",)), str(second.pickup_location))
        ok &= check("preserves cargo", contains_any(second.cargo_description, ("vegetable",)), str(second.cargo_description))
        ok &= check("adds destination", contains_any(second.dropoff_location, ("colombo",)), str(second.dropoff_location))
        ok &= check("adds quantity", contains_any(second.quantity, ("20", "box")), str(second.quantity))
        ok &= check("multi-turn request routes to ready", second_state.get("next_action") == "ready" and second.is_complete, f"action={second_state.get('next_action')}, complete={second.is_complete}")
        ok &= check("no invented weight", second.estimated_weight_kg is None, str(second.estimated_weight_kg))
        elapsed = time.monotonic() - started
        print(f"  Duration: {elapsed:.1f}s")
        print("  Final CargoRequest JSON:")
        print(second.model_dump_json(indent=2))
        passed += int(bool(ok))
        failed += int(not ok)
        scenario_results.append(("C. Multi-turn conversation", "PASS" if ok else "FAIL", elapsed, ""))
    except Exception as exc:
        failed += 1
        elapsed = time.monotonic() - started
        error = sanitize_secret(str(exc), api_key)
        print("  [FAIL] Multi-turn error: " + error)
        print(f"  Duration: {elapsed:.1f}s")
        scenario_results.append(("C. Multi-turn conversation", "FAIL", elapsed, error))

    print("\nFINAL RESULTS")
    print(f"Scenarios passed: {passed}; failed: {failed}; total: {passed + failed}")
    for name, status, latency, error in scenario_results:
        suffix = f" | Error: {error}" if error else ""
        print(f"{status}: {name} | latency={latency:.1f}s{suffix}")
    print("Final CargoRequest values (JSON):")
    print(json.dumps({name: request.model_dump(mode="json") for name, request in final_requests.items()}, ensure_ascii=False, indent=2))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
