"""OpenAI-compatible Chat Completions client with usage, latency, and JSON repair tracking."""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any

from openai import (
    APIConnectionError,
    APITimeoutError,
    InternalServerError,
    NotFoundError,
    OpenAI,
    RateLimitError,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _parse_dotenv(env_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not env_path.exists():
        return values
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        values[k.strip()] = v.strip().strip('"').strip("'")
    return values


def _get_setting(keys: tuple[str, ...], dotenv: dict[str, str], default: str | None = None) -> str | None:
    for key in keys:
        val = os.getenv(key)
        if val:
            return val
    for key in keys:
        val = dotenv.get(key)
        if val:
            return val
    return default


def load_api_key(env_path: str | Path | None = None) -> str:
    dotenv = _parse_dotenv(Path(env_path) if env_path else REPO_ROOT / ".env")
    key = _get_setting(("OPENAI_API_KEY", "EVOTAINT_API_KEY", "EVIDENCE_API_KEY"), dotenv)
    if key:
        return key
    raise RuntimeError(
        "API key not found. Set OPENAI_API_KEY (or EVOTAINT_API_KEY) in your environment "
        "or create a .env file from .env.example."
    )


def extract_json_object(text: str) -> dict[str, Any]:
    """Extract and parse a JSON object from raw LLM output."""
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*\n(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        obj = json.loads(text[start : end + 1])
        if isinstance(obj, dict):
            return obj
    raise ValueError("Could not parse JSON object from model response")


class LLMClient:
    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        env_path: str | Path | None = None,
        timeout: float | None = None,
        max_completion_tokens: int | None = None,
        max_attempts: int = 5,
    ):
        dotenv = _parse_dotenv(Path(env_path) if env_path else REPO_ROOT / ".env")
        resolved_base_url = base_url or _get_setting(
            ("OPENAI_BASE_URL", "EVOTAINT_BASE_URL"), dotenv, "https://api.openai.com/v1"
        )
        self.model = model or _get_setting(("EVOTAINT_MODEL", "OPENAI_MODEL"), dotenv, "gpt-6-luna")
        self.max_completion_tokens = max_completion_tokens or int(
            _get_setting(("EVOTAINT_MAX_TOKENS",), dotenv, "4096")
        )
        resolved_timeout = timeout or float(_get_setting(("EVOTAINT_TIMEOUT",), dotenv, "180.0"))
        self.max_attempts = max_attempts
        api_key = load_api_key(env_path)
        self.client = OpenAI(
            api_key=api_key,
            base_url=resolved_base_url,
            timeout=resolved_timeout,
            max_retries=0,
        )

    def chat_json(
        self,
        messages: list[dict[str, str]],
        log_path: Path | None = None,
        meta: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """Call chat completions and return (parsed_json, usage_stats)."""
        usage_stats = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "reasoning_tokens": 0,
            "total_tokens": 0,
            "latency_sec": 0.0,
        }
        last_err: Exception | None = None
        req_messages = list(messages)

        for attempt in range(self.max_attempts):
            t0 = time.perf_counter()
            try:
                resp = self.client.chat.completions.create(
                    model=self.model,
                    messages=req_messages,
                    max_completion_tokens=self.max_completion_tokens,
                )
                dt = time.perf_counter() - t0
                usage_stats["latency_sec"] += dt
                if resp.usage:
                    usage_stats["prompt_tokens"] += int(resp.usage.prompt_tokens or 0)
                    usage_stats["completion_tokens"] += int(resp.usage.completion_tokens or 0)
                    usage_stats["total_tokens"] += int(resp.usage.total_tokens or 0)
                    details = getattr(resp.usage, "completion_tokens_details", None)
                    if details and getattr(details, "reasoning_tokens", None) is not None:
                        usage_stats["reasoning_tokens"] += int(details.reasoning_tokens)

                if not resp or not getattr(resp, "choices", None):
                    dt = time.perf_counter() - t0
                    usage_stats["latency_sec"] += dt
                    last_err = RuntimeError(f"Empty choices in API response: {resp}")
                    time.sleep(min(2 ** attempt, 10))
                    continue

                raw_text = resp.choices[0].message.content or ""
                if log_path is not None:
                    log_path.parent.mkdir(parents=True, exist_ok=True)
                    entry = {
                        **(meta or {}),
                        "attempt": attempt,
                        "latency_sec": round(dt, 3),
                        "usage": usage_stats,
                        "raw_response": raw_text,
                    }
                    with log_path.open("a", encoding="utf-8") as fp:
                        fp.write(json.dumps(entry, ensure_ascii=False) + "\n")

                try:
                    parsed = extract_json_object(raw_text)
                    return parsed, usage_stats
                except Exception as parse_err:
                    last_err = parse_err
                    req_messages = req_messages + [
                        {"role": "assistant", "content": raw_text},
                        {
                            "role": "user",
                            "content": (
                                "Your previous response was not valid JSON. "
                                "Output ONLY a single valid JSON object matching the required schema, "
                                "with no markdown fences or extra text."
                            ),
                        },
                    ]
                    continue

            except (APIConnectionError, APITimeoutError, RateLimitError, InternalServerError, NotFoundError) as exc:
                dt = time.perf_counter() - t0
                usage_stats["latency_sec"] += dt
                last_err = exc
                is_rl = isinstance(exc, RateLimitError)
                backoff = min(5 * (2 ** attempt), 30) if is_rl else min(2 ** attempt, 10)
                time.sleep(backoff)

        raise RuntimeError(f"LLM chat_json failed after {self.max_attempts} attempts: {last_err}")
