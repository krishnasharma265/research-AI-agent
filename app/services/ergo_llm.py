import asyncio
import json
import os
import re

import httpx
from dotenv import load_dotenv

from core.config import settings

load_dotenv()

MODEL = getattr(settings, "ERGO_MODEL", None) or os.getenv("ERGO_MODEL")
REGION = (
    getattr(settings, "AWS_REGION", None)
    or getattr(settings, "REGION", None)
    or os.getenv("AWS_REGION")
    or os.getenv("REGION")
)
API_KEY = getattr(settings, "AWS_BEARER_TOKEN_BEDROCK", None) or os.getenv(
    "AWS_BEARER_TOKEN_BEDROCK"
)
BASE_URL = getattr(settings, "MANTLE_BASE_URL", None) or os.getenv("MANTLE_BASE_URL")


def _parse_json(text: str) -> dict:
    """Parse model output; tolerate ```json fences and text around the object."""
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE)
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise
        parsed = json.loads(text[start : end + 1])

    if not isinstance(parsed, dict):
        raise ValueError(f"Expected JSON object, got {type(parsed).__name__}")
    return parsed


def _get_endpoint() -> str:
    if BASE_URL:
        return f"{BASE_URL.rstrip('/')}/chat/completions"
    if not MODEL or not REGION or not API_KEY:
        missing = [
            name
            for name, val in (
                ("ERGO_MODEL", MODEL),
                ("AWS_REGION/REGION", REGION),
                ("AWS_BEARER_TOKEN_BEDROCK", API_KEY),
            )
            if not val
        ]
        raise RuntimeError(f"Missing Mantle configuration: {', '.join(missing)}")
    return f"https://bedrock-mantle.{REGION}.api.aws/v1/chat/completions"


async def ergo_call(
    messages: list,
    temperature: float = 0.2,
    max_tokens: int = 8192,
    reasoning_effort: str | None = "low",
    retries: int = 2,
    response_format: dict | None = {"type": "json_object"},
) -> dict:
    """Call the Bedrock Mantle OpenAI-compatible endpoint and return parsed JSON (dict).

    Retries transient HTTP/rate-limit, truncated-output, and JSON-parsing failures
    with backoff, and raises RuntimeError on exhaustion to match ai_service.LLM_call.
    """
    url = _get_endpoint()
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    payload: dict = {
        "model": MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if reasoning_effort is not None:
        payload["reasoning_effort"] = reasoning_effort
    if response_format is not None:
        payload["response_format"] = response_format

    last_error: Exception | None = None
    async with httpx.AsyncClient(timeout=120.0) as client:
        for attempt in range(retries + 1):
            try:
                response = await client.post(url, headers=headers, json=payload)

                if response.status_code == 429 or response.status_code >= 500:
                    retry_after = response.headers.get("retry-after")
                    delay = (
                        float(retry_after)
                        if retry_after and retry_after.replace(".", "", 1).isdigit()
                        else min(2 ** (attempt + 1), 15)
                    )
                    last_error = RuntimeError(
                        f"HTTP {response.status_code}: {response.text}"
                    )
                    if attempt < retries:
                        await asyncio.sleep(delay)
                        continue
                    break

                # Some Mantle models reject reasoning_effort or response_format; strip and retry.
                if response.status_code == 400:
                    body_lower = response.text.lower()
                    stripped = False
                    for opt in ("reasoning_effort", "response_format"):
                        if opt in payload and opt in body_lower:
                            payload.pop(opt)
                            stripped = True
                    if stripped:
                        last_error = RuntimeError(
                            f"HTTP 400: {response.text}"
                        )
                        continue
                    raise RuntimeError(f"HTTP 400: {response.text}")

                if response.status_code >= 400:
                    raise RuntimeError(
                        f"HTTP {response.status_code}: {response.text}"
                    )

                data = response.json()
                choice = data["choices"][0]
                content = choice["message"]["content"]
                if isinstance(content, list):
                    content = "".join(
                        part.get("text", "")
                        for part in content
                        if isinstance(part, dict)
                    )
                if not content:
                    raise ValueError(
                        f"Empty model content (finish_reason={choice.get('finish_reason')})"
                    )
                try:
                    return _parse_json(content)
                except Exception as parse_err:
                    raise ValueError(
                        f"{parse_err} (finish_reason={choice.get('finish_reason')})"
                    ) from parse_err

            except Exception as e:
                last_error = e
                if (
                    isinstance(e, RuntimeError)
                    and str(e).startswith("HTTP 4")
                    and not str(e).startswith("HTTP 429")
                ):
                    break
                if attempt < retries:
                    await asyncio.sleep(min(2**attempt, 10))

    raise RuntimeError(f"LLM call failed: {last_error}")


async def LLM_call(
    messages: list,
    temperature: float = 0.2,
    max_tokens: int = 8192,
    retries: int = 2,
    reasoning_effort: str | None = "low",
) -> dict:
    """Drop-in alias matching services.ai_service.LLM_call."""
    return await ergo_call(
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        reasoning_effort=reasoning_effort,
        retries=retries,
    )
