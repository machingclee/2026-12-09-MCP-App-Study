"""Model loader using OpenAI-compatible models (OpenAI / DeepSeek) via Strands."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from strands.models import OpenAIModel

# Load agentcore/.env.local before reading env vars so direct imports/tests see keys too.
_PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(_PROJECT_ROOT / "agentcore" / ".env.local", override=True)


def load_model() -> OpenAIModel:
    """Return an OpenAIModel configured from OPENAI_API_KEY or DEEPSEEK_API_KEY."""
    api_key = os.getenv("DEEPSEEK_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Missing API key. Set DEEPSEEK_API_KEY or OPENAI_API_KEY in agentcore/agentcore/.env.local."
        )

    if os.getenv("DEEPSEEK_API_KEY"):
        base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
        model_id = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    else:
        base_url = os.getenv("OPENAI_BASE_URL")
        model_id = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    client_args: dict[str, Any] = {"api_key": api_key}
    if base_url:
        client_args["base_url"] = base_url

    return OpenAIModel(client_args=client_args, model_id=model_id)
