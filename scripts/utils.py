"""
Shared utility functions for the Clara Answers Onboarding Pipeline.
"""

import json
import os
import re
import logging
from datetime import datetime, timezone
from pathlib import Path

import google.generativeai as genai

logger = logging.getLogger("clara_pipeline")

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parent.parent
PROMPTS_DIR = REPO_ROOT / "prompts"


def _resolve_base_path(env_var: str, default_relative: str) -> Path:
    """Resolve a base path from env or fall back to a repo-relative default."""
    raw = os.environ.get(env_var, "")
    if raw:
        p = Path(raw)
        if not p.is_absolute():
            p = REPO_ROOT / p
        return p
    return REPO_ROOT / default_relative


def outputs_base() -> Path:
    return _resolve_base_path("PIPELINE_BASE_PATH", "outputs/accounts")


def inputs_base() -> Path:
    return _resolve_base_path("INPUTS_BASE_PATH", "inputs")


# ---------------------------------------------------------------------------
# JSON helpers
# ---------------------------------------------------------------------------


def load_json(path: str | Path) -> dict | None:
    """Load a JSON file. Returns None if the file is missing or invalid."""
    path = Path(path)
    if not path.exists():
        logger.warning("File not found: %s", path)
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as exc:
        logger.error("Failed to read JSON from %s: %s", path, exc)
        return None


def save_json(path: str | Path, data: dict) -> None:
    """Save *data* as pretty-printed JSON, creating parent dirs as needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    logger.info("Saved: %s", path)


# ---------------------------------------------------------------------------
# Prompt helpers
# ---------------------------------------------------------------------------


def load_prompt(prompt_name: str) -> str:
    """Load a prompt template from the prompts/ directory."""
    path = PROMPTS_DIR / prompt_name
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Gemini API
# ---------------------------------------------------------------------------


def call_gemini(prompt_text: str, api_key: str) -> str | None:
    """Call the Gemini API (gemini-2.5-flash) and return the raw text response."""
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(prompt_text)
        return response.text
    except Exception as exc:
        logger.error("Gemini API call failed: %s", exc)
        return None


# ---------------------------------------------------------------------------
# LLM response parsing
# ---------------------------------------------------------------------------


def parse_llm_json(raw_text: str) -> dict | None:
    """Strip markdown fences and parse JSON safely."""
    if raw_text is None:
        return None
    # Remove ```json ... ``` fences
    cleaned = re.sub(r"```(?:json)?\s*", "", raw_text)
    cleaned = cleaned.strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        logger.error("JSON parse error: %s\nRaw text:\n%s", exc, raw_text[:500])
        return None


# ---------------------------------------------------------------------------
# Timestamps
# ---------------------------------------------------------------------------


def get_timestamp() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()
