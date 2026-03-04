"""
task_tracker.py — Creates and updates local task-tracking entries for each
account processed by the pipeline.

Each account gets a task entry in ``outputs/tasks.json``.  The file is
append-safe and idempotent: re-running the pipeline for the same account
simply updates the existing entry.

Usage (CLI):
    python task_tracker.py --account_id account_001 --action create --stage demo

Can also be imported:
    from task_tracker import create_task, update_task, load_tasks
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from utils import get_timestamp, load_json, save_json, REPO_ROOT

logger = logging.getLogger("clara_pipeline.task_tracker")

TASKS_FILE = REPO_ROOT / "outputs" / "tasks.json"


def _load_tasks() -> list[dict]:
    """Load the global tasks list, returning [] if the file doesn't exist."""
    data = load_json(TASKS_FILE)
    if data is None:
        return []
    if isinstance(data, list):
        return data
    return data.get("tasks", [])


def _save_tasks(tasks: list[dict]) -> None:
    save_json(TASKS_FILE, {"tasks": tasks, "updated_at": get_timestamp()})


def _find_task(tasks: list[dict], account_id: str) -> dict | None:
    for t in tasks:
        if t.get("account_id") == account_id:
            return t
    return None


def create_task(
    account_id: str,
    company_name: str | None = None,
    stage: str = "demo",
) -> dict:
    """
    Create (or update) a task entry for *account_id*.

    Parameters
    ----------
    account_id : str
        e.g. ``"account_001"``
    company_name : str | None
        Extracted company name, shown in the task title.
    stage : str
        ``"demo"`` or ``"onboarding"``

    Returns
    -------
    dict  — the task entry that was written
    """
    tasks = _load_tasks()
    now = get_timestamp()

    existing = _find_task(tasks, account_id)
    if existing is not None:
        # Update in-place
        existing["status"] = (
            "v1_complete" if stage == "demo" else "v2_complete"
        )
        existing["company_name"] = company_name or existing.get("company_name")
        existing["updated_at"] = now
        existing["history"].append({
            "action": f"{stage}_processed",
            "timestamp": now,
        })
        _save_tasks(tasks)
        logger.info("Task updated for %s (stage=%s)", account_id, stage)
        return existing

    # New task
    task: dict = {
        "task_id": f"TASK-{account_id.replace('account_', '')}",
        "account_id": account_id,
        "title": f"Configure Clara Agent — {company_name or account_id}",
        "company_name": company_name,
        "status": "v1_complete" if stage == "demo" else "v2_complete",
        "assignee": "pipeline-auto",
        "created_at": now,
        "updated_at": now,
        "due_date": None,
        "priority": "high",
        "labels": ["auto-generated", stage],
        "history": [
            {"action": "task_created", "timestamp": now},
            {"action": f"{stage}_processed", "timestamp": now},
        ],
        "v1_artifacts": {
            "account_memo": f"outputs/accounts/{account_id}/v1/account_memo.json",
            "agent_spec": f"outputs/accounts/{account_id}/v1/agent_spec.json",
        },
        "v2_artifacts": {
            "account_memo": f"outputs/accounts/{account_id}/v2/account_memo.json",
            "agent_spec": f"outputs/accounts/{account_id}/v2/agent_spec.json",
            "changelog": f"outputs/accounts/{account_id}/v2/changelog.json",
        },
    }

    tasks.append(task)
    _save_tasks(tasks)
    logger.info("Task created for %s (stage=%s)", account_id, stage)
    return task


def update_task(account_id: str, **fields) -> dict | None:
    """Update arbitrary fields on an existing task."""
    tasks = _load_tasks()
    existing = _find_task(tasks, account_id)
    if existing is None:
        logger.warning("No task found for %s — nothing to update", account_id)
        return None

    now = get_timestamp()
    for k, v in fields.items():
        existing[k] = v
    existing["updated_at"] = now
    existing["history"].append({
        "action": "fields_updated",
        "fields": list(fields.keys()),
        "timestamp": now,
    })

    _save_tasks(tasks)
    return existing


def load_tasks() -> list[dict]:
    """Public read-only accessor."""
    return _load_tasks()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    parser = argparse.ArgumentParser(description="Manage pipeline tasks")
    parser.add_argument("--account_id", required=True)
    parser.add_argument(
        "--action",
        required=True,
        choices=["create", "update", "list"],
    )
    parser.add_argument("--stage", default="demo", choices=["demo", "onboarding"])
    parser.add_argument("--company_name", default=None)
    args = parser.parse_args()

    if args.action == "list":
        import json
        print(json.dumps(_load_tasks(), indent=2))
    elif args.action == "create":
        task = create_task(args.account_id, args.company_name, args.stage)
        print(f"[{args.account_id}] task '{task['task_id']}' — {task['status']}")
    elif args.action == "update":
        task = update_task(args.account_id, status="manual_review")
        if task:
            print(f"[{args.account_id}] task updated")


if __name__ == "__main__":
    main()
