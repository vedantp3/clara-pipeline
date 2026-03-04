"""
extract_memo.py — Calls Gemini API and extracts an Account Memo JSON from a
call transcript.

Usage (CLI):
    python extract_memo.py --account_id account_001 \
        --path ../inputs/demo/account_001_demo.txt --type demo

Can also be imported:
    from extract_memo import extract_memo
"""

import argparse
import logging
import os
import sys
from pathlib import Path

# Allow running as a script from anywhere
sys.path.insert(0, str(Path(__file__).resolve().parent))

from utils import (
    call_gemini,
    get_timestamp,
    load_prompt,
    outputs_base,
    parse_llm_json,
    save_json,
)

logger = logging.getLogger("clara_pipeline.extract_memo")

# Every field that MUST exist in the final memo
REQUIRED_TOP_LEVEL = [
    "company_name", "contact_name", "contact_email", "contact_phone",
    "office_address", "business_hours", "services_supported",
    "emergency_definition", "emergency_routing_rules",
    "non_emergency_routing_rules", "call_transfer_rules",
    "integration_constraints", "after_hours_flow_summary",
    "office_hours_flow_summary", "questions_or_unknowns", "notes",
]


def _ensure_schema(data: dict) -> dict:
    """Guarantee all required fields exist; flag missing ones."""
    unknowns: list[str] = data.get("questions_or_unknowns", []) or []

    for field in REQUIRED_TOP_LEVEL:
        if field not in data or data[field] is None:
            data.setdefault(field, None)
            if field not in ("questions_or_unknowns", "notes"):
                unknowns.append(f"{field} not found in transcript")

    # Nested defaults
    if not isinstance(data.get("business_hours"), dict):
        data["business_hours"] = {
            "days": [], "start": None, "end": None, "timezone": None
        }
        unknowns.append("business_hours not found in transcript")
    else:
        bh = data["business_hours"]
        for k in ("days", "start", "end", "timezone"):
            if k not in bh or bh[k] is None:
                bh.setdefault(k, [] if k == "days" else None)
                unknowns.append(f"business_hours.{k} not confirmed")

    if not isinstance(data.get("emergency_routing_rules"), dict):
        data["emergency_routing_rules"] = {
            "primary_contact": None, "primary_phone": None,
            "secondary_contact": None, "secondary_phone": None,
            "order": [], "fallback": None,
        }
        unknowns.append("emergency_routing_rules not found in transcript")

    if not isinstance(data.get("non_emergency_routing_rules"), dict):
        data["non_emergency_routing_rules"] = {
            "action": None, "collect_fields": [],
        }

    if not isinstance(data.get("call_transfer_rules"), dict):
        data["call_transfer_rules"] = {
            "transfer_timeout_seconds": None, "retry_count": None,
            "on_transfer_fail": None,
        }

    # Deduplicate unknowns
    data["questions_or_unknowns"] = list(dict.fromkeys(unknowns))
    return data


def extract_memo(transcript_path: str, account_id: str, call_type: str) -> dict | None:
    """
    Read a transcript, send it to Gemini, and return a validated Account Memo.

    Parameters
    ----------
    transcript_path : str
        Path to the .txt transcript file.
    account_id : str
        e.g. "account_001"
    call_type : str
        "demo" or "onboarding"

    Returns
    -------
    dict or None
    """
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        logger.error("GEMINI_API_KEY is not set.")
        return None

    # 1. Read transcript
    tp = Path(transcript_path)
    if not tp.exists():
        logger.error("Transcript file not found: %s", tp)
        return None
    transcript_text = tp.read_text(encoding="utf-8")

    # 2. Load prompt
    prompt_file = (
        "demo_extraction.txt" if call_type == "demo"
        else "onboarding_extraction.txt"
    )
    prompt_template = load_prompt(prompt_file)

    # 3. Replace placeholder
    prompt = prompt_template.replace("{TRANSCRIPT}", transcript_text)

    # 4. Call Gemini
    raw_response = call_gemini(prompt, api_key)
    if raw_response is None:
        logger.error("Gemini returned no response for %s", account_id)
        return None

    # 5. Parse JSON
    data = parse_llm_json(raw_response)
    if data is None:
        logger.error("Failed to parse Gemini JSON for %s", account_id)
        return None

    # 6. Validate / fill
    data = _ensure_schema(data)

    # 7. Add metadata
    now = get_timestamp()
    data["account_id"] = account_id
    data["schema_version"] = "1.0"
    data["memo_version"] = "v1" if call_type == "demo" else "v2"
    data["created_at"] = now
    data["updated_at"] = now

    return data


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    parser = argparse.ArgumentParser(description="Extract Account Memo from transcript")
    parser.add_argument("--account_id", required=True)
    parser.add_argument("--path", required=True, help="Path to transcript .txt")
    parser.add_argument("--type", required=True, choices=["demo", "onboarding"])
    args = parser.parse_args()

    # Load .env if available
    try:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    except ImportError:
        pass

    memo = extract_memo(args.path, args.account_id, args.type)
    if memo is None:
        print(f"[{args.account_id}] extraction FAILED", file=sys.stderr)
        sys.exit(1)

    # Determine version dir
    version = "v1" if args.type == "demo" else "v2"
    out_dir = outputs_base() / args.account_id / version
    save_json(out_dir / "account_memo.json", memo)
    print(f"[{args.account_id}] {version} memo saved to {out_dir / 'account_memo.json'}")


if __name__ == "__main__":
    main()
