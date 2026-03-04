"""
apply_onboarding_patch.py — Diffs v1 and onboarding memo, produces v2 memo,
v2 agent spec, and changelog.

Usage (CLI):
    python apply_onboarding_patch.py --account_id account_001

Can also be imported:
    from apply_onboarding_patch import apply_patch
"""

import argparse
import copy
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from generate_agent_spec import generate_agent_spec
from utils import get_timestamp, load_json, outputs_base, save_json

logger = logging.getLogger("clara_pipeline.apply_patch")


def _flatten(d: dict, prefix: str = "") -> dict:
    """Flatten a nested dict into dot-separated keys."""
    items: dict = {}
    for k, v in d.items():
        key = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            items.update(_flatten(v, key))
        else:
            items[key] = v
    return items


def _set_nested(d: dict, dotted_key: str, value):
    """Set a value in a nested dict using a dot-separated key."""
    parts = dotted_key.split(".")
    for part in parts[:-1]:
        d = d.setdefault(part, {})
    d[parts[-1]] = value


def apply_patch(
    account_id: str,
    v1_memo: dict,
    onboarding_memo: dict,
) -> tuple[dict, dict, dict]:
    """
    Deep-merge v1_memo with onboarding_memo to produce v2_memo, v2 agent spec,
    and a changelog dict.

    Merge rules:
    - onboarding values override v1 if they are NOT null
    - If v1 had a value and onboarding has null → keep v1 (no regression)
    - Differences are logged in the changelog

    Returns
    -------
    (v2_memo, v2_agent_spec, changelog)
    """
    v2 = copy.deepcopy(v1_memo)

    flat_v1 = _flatten(v1_memo)
    flat_ob = _flatten(onboarding_memo)

    changes: list[dict] = []
    fields_unchanged: list[str] = []
    questions_resolved: list[str] = []
    questions_still_open: list[str] = []

    # Skip metadata fields during comparison
    skip = {
        "account_id", "schema_version", "memo_version",
        "created_at", "updated_at",
    }

    all_keys = sorted(set(flat_v1.keys()) | set(flat_ob.keys()))
    for key in all_keys:
        if key in skip or key.startswith("questions_or_unknowns"):
            continue

        v1_val = flat_v1.get(key)
        ob_val = flat_ob.get(key)

        # If onboarding provides a non-null value that differs → override
        if ob_val is not None and ob_val != v1_val:
            _set_nested(v2, key, ob_val)
            changes.append({
                "field": key,
                "v1_value": v1_val,
                "v2_value": ob_val,
                "reason": "confirmed during onboarding call",
            })
        else:
            fields_unchanged.append(key)

    # Resolve questions
    v1_questions = set(v1_memo.get("questions_or_unknowns") or [])
    ob_questions = set(onboarding_memo.get("questions_or_unknowns") or [])

    for q in v1_questions:
        # A question is "resolved" if the relevant field now has a value
        field_hint = q.split(" ")[0]  # rough heuristic
        flat_v2 = _flatten(v2)
        resolved = False
        for k, v in flat_v2.items():
            if field_hint.lower() in k.lower() and v is not None:
                resolved = True
                break
        if resolved:
            questions_resolved.append(q)
        else:
            questions_still_open.append(q)

    # Add any new questions from onboarding
    for q in ob_questions:
        if q not in questions_resolved and q not in questions_still_open:
            questions_still_open.append(q)

    v2["questions_or_unknowns"] = questions_still_open

    # Update metadata
    now = get_timestamp()
    v2["account_id"] = account_id
    v2["memo_version"] = "v2"
    v2["updated_at"] = now

    # Generate v2 agent spec
    v2_spec = generate_agent_spec(v2, version="v2")

    # Build changelog
    changelog = {
        "account_id": account_id,
        "changed_at": now,
        "changes": changes,
        "fields_unchanged": fields_unchanged,
        "questions_resolved": questions_resolved,
        "questions_still_open": questions_still_open,
    }

    return v2, v2_spec, changelog


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    parser = argparse.ArgumentParser(description="Apply onboarding patch")
    parser.add_argument("--account_id", required=True)
    args = parser.parse_args()

    base = outputs_base() / args.account_id
    v1_memo = load_json(base / "v1" / "account_memo.json")
    if v1_memo is None:
        print(f"[{args.account_id}] v1 memo not found", file=sys.stderr)
        sys.exit(1)

    # The onboarding memo should already be extracted and stored temporarily
    # or we re-extract it. For CLI usage, we expect it exists as v2 draft.
    ob_memo_path = base / "v2" / "account_memo.json"
    ob_memo = load_json(ob_memo_path)
    if ob_memo is None:
        print(
            f"[{args.account_id}] onboarding memo not found at {ob_memo_path}. "
            "Run extract_memo.py first with --type=onboarding.",
            file=sys.stderr,
        )
        sys.exit(1)

    v2_memo, v2_spec, changelog = apply_patch(args.account_id, v1_memo, ob_memo)

    save_json(base / "v2" / "account_memo.json", v2_memo)
    save_json(base / "v2" / "agent_spec.json", v2_spec)
    save_json(base / "v2" / "changelog.json", changelog)

    print(f"[{args.account_id}] v2 patch applied — {len(changelog['changes'])} field(s) changed")


if __name__ == "__main__":
    main()
