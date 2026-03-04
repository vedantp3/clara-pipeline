"""
generate_agent_spec.py — Generates a Retell Agent Draft Spec JSON from an
Account Memo dict.

Usage (CLI):
    python generate_agent_spec.py --account_id account_001 --version v1

Can also be imported:
    from generate_agent_spec import generate_agent_spec
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from utils import get_timestamp, load_json, load_prompt, outputs_base, save_json

logger = logging.getLogger("clara_pipeline.generate_agent_spec")


def _safe(value, placeholder: str = "[TBD]") -> str:
    """Return the value as a string, or a safe placeholder if None/empty."""
    if value is None or value == "" or value == []:
        return placeholder
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return str(value)


def _business_hours_human(memo: dict) -> str:
    bh = memo.get("business_hours") or {}
    days = bh.get("days") or []
    start = bh.get("start")
    end = bh.get("end")

    if not days or not start or not end:
        return "[BUSINESS_HOURS_TBD]"

    if len(days) >= 2:
        day_range = f"{days[0]}–{days[-1]}"
    else:
        day_range = ", ".join(days)

    return f"{day_range}, {start}–{end}"


def generate_agent_spec(memo: dict, version: str = "v1") -> dict:
    """
    Build a Retell Agent Spec dict from an account memo.

    Parameters
    ----------
    memo : dict
        A validated Account Memo.
    version : str
        "v1" or "v2".

    Returns
    -------
    dict
    """
    company = _safe(memo.get("company_name"), "[COMPANY_NAME_TBD]")
    tz = _safe(memo.get("business_hours", {}).get("timezone"), "[TIMEZONE_TBD]")
    bh_human = _business_hours_human(memo)
    office_addr = _safe(memo.get("office_address"), "[OFFICE_ADDRESS_TBD]")

    er = memo.get("emergency_routing_rules") or {}
    primary_contact = _safe(er.get("primary_contact"), "[EMERGENCY_CONTACT_TBD]")
    primary_phone = _safe(er.get("primary_phone"), "[ON_CALL_PHONE]")

    ctr = memo.get("call_transfer_rules") or {}
    timeout = ctr.get("transfer_timeout_seconds") or 60

    emergency_def = _safe(memo.get("emergency_definition"), "[EMERGENCY_DEFINITION_TBD]")

    # Build system prompt from template
    try:
        template = load_prompt("agent_prompt_template.txt")
    except FileNotFoundError:
        template = "TEMPLATE NOT FOUND"

    system_prompt = (
        template
        .replace("{COMPANY_NAME}", company)
        .replace("{BUSINESS_HOURS_HUMAN_READABLE}", bh_human)
        .replace("{TIMEZONE}", tz)
        .replace("{OFFICE_ADDRESS}", office_addr)
        .replace("{EMERGENCY_DEFINITION}", emergency_def)
        .replace("{PRIMARY_EMERGENCY_CONTACT}", primary_contact)
        .replace("{PRIMARY_EMERGENCY_PHONE}", primary_phone)
        .replace("{TRANSFER_TIMEOUT}", str(timeout))
    )

    now = get_timestamp()

    emergency_contacts = []
    if er.get("primary_contact") or er.get("primary_phone"):
        emergency_contacts.append({
            "name": er.get("primary_contact"),
            "phone": er.get("primary_phone"),
            "role": "primary",
        })
    if er.get("secondary_contact") or er.get("secondary_phone"):
        emergency_contacts.append({
            "name": er.get("secondary_contact"),
            "phone": er.get("secondary_phone"),
            "role": "secondary",
        })

    on_fail = _safe(
        ctr.get("on_transfer_fail"),
        "I'm sorry, I wasn't able to reach our team right now. "
        "I've noted your information and someone will call you back as soon as possible."
    )

    spec: dict = {
        "agent_name": f"Clara - {company}",
        "version": version,
        "created_at": now,
        "voice_style": "professional, calm, friendly",
        "language": "en-US",
        "timezone": tz,
        "business_hours": bh_human,
        "system_prompt": system_prompt,
        "key_variables": {
            "company_name": company,
            "business_hours_human_readable": bh_human,
            "emergency_contacts": emergency_contacts,
            "office_address": memo.get("office_address"),
            "timezone": memo.get("business_hours", {}).get("timezone"),
        },
        "call_transfer_protocol": {
            "method": "warm_transfer",
            "timeout_seconds": timeout,
            "announce_transfer": True,
            "transfer_announcement":
                "Please hold while I connect you with our on-call technician.",
        },
        "fallback_protocol": {
            "on_transfer_fail": "apologize_and_collect",
            "script": on_fail,
        },
        "tool_invocation_placeholders": [
            "transfer_call",
            "log_call_details",
            "send_dispatch_notification",
        ],
        "notes": memo.get("notes"),
    }

    return spec


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    parser = argparse.ArgumentParser(description="Generate Retell Agent Spec")
    parser.add_argument("--account_id", required=True)
    parser.add_argument("--version", default="v1", choices=["v1", "v2"])
    args = parser.parse_args()

    memo_path = outputs_base() / args.account_id / args.version / "account_memo.json"
    memo = load_json(memo_path)
    if memo is None:
        print(f"[{args.account_id}] memo not found at {memo_path}", file=sys.stderr)
        sys.exit(1)

    spec = generate_agent_spec(memo, args.version)
    out_path = outputs_base() / args.account_id / args.version / "agent_spec.json"
    save_json(out_path, spec)
    print(f"[{args.account_id}] {args.version} agent spec saved to {out_path}")


if __name__ == "__main__":
    main()
