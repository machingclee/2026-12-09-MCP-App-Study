"""Model loader supporting real OpenAI/DeepSeek APIs plus a zero-key LocalDemoModel."""

from __future__ import annotations

import json
import os
import uuid
from typing import Any, AsyncIterable

from strands.models.model import Model
from strands.models.openai import OpenAIModel
from strands.types.content import Messages
from strands.types.streaming import StreamEvent
from strands.types.tools import ToolChoice, ToolSpec


class LocalDemoModel(Model):
    """Deterministic Strands Model for local study without cloud API keys.

    Turn 1 (user text): emits a genuine Strands toolUse call to `search_stations`.
    Turn 2 (toolResult): streams a concise markdown summary of the returned stations.
    """

    def __init__(self) -> None:
        self._config: dict[str, Any] = {"model_id": "local-demo-model"}

    def update_config(self, **model_config: Any) -> None:
        self._config.update(model_config)

    def get_config(self) -> dict[str, Any]:
        return dict(self._config)

    async def structured_output(self, output_model: Any, prompt: Any, system_prompt: str | None = None, **kwargs: Any) -> AsyncIterable[Any]:
        raise NotImplementedError("LocalDemoModel does not implement structured_output")

    async def stream(
        self,
        messages: Messages,
        tool_specs: list[ToolSpec] | None = None,
        system_prompt: str | None = None,
        *,
        tool_choice: ToolChoice | None = None,
        system_prompt_content: Any = None,
        invocation_state: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> AsyncIterable[StreamEvent]:
        last_msg = messages[-1] if messages else {}
        content_blocks = last_msg.get("content", []) if isinstance(last_msg, dict) else []

        # Detect if Strands is passing back a toolResult from search_stations.
        tool_result_text = None
        for block in content_blocks:
            if isinstance(block, dict) and "toolResult" in block:
                tr_blocks = block["toolResult"].get("content", [])
                parts = []
                for item in tr_blocks:
                    if isinstance(item, dict) and "text" in item:
                        parts.append(item["text"])
                    elif isinstance(item, dict) and "json" in item:
                        parts.append(json.dumps(item["json"]))
                tool_result_text = "\n".join(parts)

        yield {"messageStart": {"role": "assistant"}}

        if tool_result_text is None:
            # First step: extract user query and invoke search_stations.
            user_text = ""
            for block in content_blocks:
                if isinstance(block, dict) and "text" in block:
                    user_text += block["text"]

            query = ""
            lower = user_text.lower()
            for keyword in ("ocpp", "ocpi", "kowloon", "admiralty", "tsuen wan", "sha tin", "maintenance", "charging", "online", "fleet"):
                if keyword in lower:
                    query = keyword
                    break

            tool_use_id = f"tooluse_{uuid.uuid4().hex[:10]}"
            yield {
                "contentBlockStart": {
                    "contentBlockIndex": 0,
                    "start": {"toolUse": {"toolUseId": tool_use_id, "name": "search_stations"}},
                }
            }
            yield {
                "contentBlockDelta": {
                    "contentBlockIndex": 0,
                    "delta": {"toolUse": {"input": json.dumps({"query": query})}},
                }
            }
            yield {"contentBlockStop": {"contentBlockIndex": 0}}
            yield {"messageStop": {"stopReason": "tool_use"}}
            return

        # Second step: stream a short natural-language summary beneath the MCP App card.
        summary = "Here are the matching HKEV charging stations. Use the interactive card above to filter by status or tag, inspect diagnostics, or bookmark a station."
        try:
            parsed = json.loads(tool_result_text)
            if isinstance(parsed, dict) and isinstance(parsed.get("stations"), list):
                names = [f"- **{s['name']}** (`{s['station_id']}`): {s['status']}, {s['power_kw']} kW ({s['protocol']})" for s in parsed["stations"]]
                summary = (
                    f"Found {parsed.get('total_found', len(names))} stations. "
                    "You can inspect diagnostics, bookmark stations, or send a follow-up directly from the interactive MCP App card:\n\n"
                    + "\n".join(names)
                )
        except Exception:
            pass

        yield {"contentBlockStart": {"contentBlockIndex": 0, "start": {}}}
        yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": summary}}}
        yield {"contentBlockStop": {"contentBlockIndex": 0}}
        yield {"messageStop": {"stopReason": "end_turn"}}


def load_model() -> Model:
    """Use OpenAI/DeepSeek when configured, otherwise fall back to LocalDemoModel."""
    if os.getenv("DEMO_MOCK_MODEL") == "1":
        return LocalDemoModel()

    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        return LocalDemoModel()

    base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("DEEPSEEK_BASE_URL")
    model_id = os.getenv("OPENAI_MODEL") or os.getenv("DEEPSEEK_MODEL") or "gpt-4o-mini"
    client_args: dict[str, Any] = {"api_key": api_key}
    if base_url:
        client_args["base_url"] = base_url

    return OpenAIModel(client_args=client_args, model_id=model_id)
