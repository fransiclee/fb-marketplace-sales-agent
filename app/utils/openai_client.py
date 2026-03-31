"""Reusable OpenAI client helper for chat completions."""

import os
from typing import Optional

def complete(
    user_content: str,
    system_content: Optional[str] = None,
    model: str = "gpt-4o-mini",
    max_tokens: int = 256,
    temperature: float = 0.7,
) -> Optional[str]:
    """
    Call OpenAI Chat Completions API. Returns the assistant message text or None on failure.
    """
    try:
        from openai import OpenAI
    except ImportError:
        return None

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None

    client = OpenAI(api_key=api_key)
    messages = []
    if system_content:
        messages.append({"role": "system", "content": system_content})
    messages.append({"role": "user", "content": user_content})

    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        choice = response.choices[0] if response.choices else None
        if choice and choice.message and choice.message.content:
            return choice.message.content.strip()
        return None
    except Exception:
        return None
