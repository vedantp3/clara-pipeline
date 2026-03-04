"""
batch_run.py — Runs the full Clara Answers pipeline on all 10 input transcript
files, producing v1 and v2 outputs for every account.

Usage:
    cd clara-pipeline
    python scripts/batch_run.py
"""

import logging
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from apply_onboarding_patch import apply_patch
from extract_memo import extract_memo
from generate_agent_spec import generate_agent_spec
from task_tracker import create_task
from utils import inputs_base, load_json, outputs_base, save_json

logger = logging.getLogger("clara_pipeline.batch_run")

SLEEP_BETWEEN_CALLS = 1  # seconds — respect Gemini free-tier rate limits


def _account_id_from_filename(filename: str) -> str:
    """Derive account_id from e.g. 'account_001_demo.txt' -> 'account_001'."""
    m = re.match(r"(account_\d+)", filename)
    if m:
        return m.group(1)
    raise ValueError(f"Cannot derive account_id from filename: {filename}")


def run() -> None:
    base_in = inputs_base()
    base_out = outputs_base()

    demo_dir = base_in / "demo"
    onboarding_dir = base_in / "onboarding"

    if not demo_dir.exists():
        logger.error("Demo input directory not found: %s", demo_dir)
        sys.exit(1)

    # ---- Phase 1: Demo → v1 --------------------------------------------------
    demo_files = sorted(demo_dir.glob("*.txt"))
    demo_ok = 0
    demo_total = len(demo_files)

    print(f"\n{'='*60}")
    print(f"  Clara Pipeline — Phase 1: Demo Processing ({demo_total} files)")
    print(f"{'='*60}\n")

    for df in demo_files:
        try:
            account_id = _account_id_from_filename(df.name)
        except ValueError as e:
            logger.warning(str(e))
            continue

        print(f"  Processing {account_id} (demo) ...", end=" ", flush=True)

        v1_memo = extract_memo(str(df), account_id, "demo")
        if v1_memo is None:
            print("FAILED (extraction)")
            continue

        v1_spec = generate_agent_spec(v1_memo, "v1")

        out_dir = base_out / account_id / "v1"
        save_json(out_dir / "account_memo.json", v1_memo)
        save_json(out_dir / "agent_spec.json", v1_spec)

        # Create / update task tracker entry
        create_task(
            account_id,
            company_name=v1_memo.get("company_name"),
            stage="demo",
        )

        print("OK")
        demo_ok += 1

        time.sleep(SLEEP_BETWEEN_CALLS)

    # ---- Phase 2: Onboarding → v2 -------------------------------------------
    onboarding_files = sorted(onboarding_dir.glob("*.txt")) if onboarding_dir.exists() else []
    onb_ok = 0
    onb_total = len(onboarding_files)

    print(f"\n{'='*60}")
    print(f"  Clara Pipeline — Phase 2: Onboarding Processing ({onb_total} files)")
    print(f"{'='*60}\n")

    for of in onboarding_files:
        try:
            account_id = _account_id_from_filename(of.name)
        except ValueError as e:
            logger.warning(str(e))
            continue

        print(f"  Processing {account_id} (onboarding) ...", end=" ", flush=True)

        # Load existing v1 memo
        v1_memo = load_json(base_out / account_id / "v1" / "account_memo.json")
        if v1_memo is None:
            print("FAILED (v1 memo not found)")
            continue

        # Extract onboarding memo
        ob_memo = extract_memo(str(of), account_id, "onboarding")
        if ob_memo is None:
            print("FAILED (extraction)")
            continue

        time.sleep(SLEEP_BETWEEN_CALLS)

        # Apply patch
        v2_memo, v2_spec, changelog = apply_patch(account_id, v1_memo, ob_memo)

        out_dir = base_out / account_id / "v2"
        save_json(out_dir / "account_memo.json", v2_memo)
        save_json(out_dir / "agent_spec.json", v2_spec)
        save_json(out_dir / "changelog.json", changelog)

        # Update task tracker entry
        create_task(
            account_id,
            company_name=v2_memo.get("company_name"),
            stage="onboarding",
        )

        n_changes = len(changelog.get("changes", []))
        print(f"OK ({n_changes} fields changed)")
        onb_ok += 1

    # ---- Summary -------------------------------------------------------------
    print(f"\n{'='*60}")
    print(f"  Pipeline complete: {demo_ok}/{demo_total} demo accounts OK, "
          f"{onb_ok}/{onb_total} onboarding accounts OK")
    print(f"{'='*60}\n")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    # Load .env
    try:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    except ImportError:
        pass

    if not os.environ.get("GEMINI_API_KEY"):
        print("ERROR: GEMINI_API_KEY not set. Copy .env.example to .env and fill it in.",
              file=sys.stderr)
        sys.exit(1)

    run()


if __name__ == "__main__":
    main()
