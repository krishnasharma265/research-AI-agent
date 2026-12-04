import asyncio
import json
import re

from groq import Groq
from core.config import settings

client = Groq(api_key=settings.GROQ_API_KEY)

MODEL = "openai/gpt-oss-120b"


def _parse_json(text: str):
    """Parse model output; tolerate ```json fences and text around the object."""
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            return json.loads(text[start:end + 1])
        raise


async def LLM_call(messages, temperature: float = 0.2, max_tokens: int = 4096, retries: int = 1):
    """Call the LLM and return the parsed JSON object (dict).

    Raises on failure instead of returning an error string, so callers never
    try to index a str as if it were the expected dict.
    """
    last_error = None
    for _ in range(retries + 1):
        try:
            response = await asyncio.to_thread(
                lambda: client.chat.completions.create(
                    model=MODEL,
                    messages=messages,
                    max_tokens=max_tokens,   # reasoning tokens count too: keep it generous
                    temperature=temperature,  # low = stable JSON
                    response_format={"type": "json_object"},
                )
            )
            return _parse_json(response.choices[0].message.content)
        except Exception as e:  # network error, bad JSON, truncated output ...
            last_error = e
    raise RuntimeError(f"LLM call failed: {last_error}")
