# groq_client.py
# Handles all communication with the Groq API.
# Every function here does exactly one thing.

import os
import httpx
from groq import Groq
from dotenv import load_dotenv

# Load the GROQ_API_KEY from the .env file (if present)
load_dotenv()


def get_groq_client() -> Groq:
    """Create and return a Groq client using the API key from .env."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError(
            "GROQ_API_KEY not found in environment. "
            "Create a .env file with GROQ_API_KEY=your_key_here. "
            "See .env.example for the exact format."
        )
    # verify=False bypasses the Windows SSL certificate issue
    http_client = httpx.Client(verify=False)
    return Groq(api_key=api_key, http_client=http_client)


def call_groq_api(
    system_prompt: str,
    user_message: str,
    model: str = "llama-3.3-70b-versatile",
    max_tokens: int = 512,
    temperature: float = 0.7,
) -> str:
    """
    Send a single-turn message to Groq and return the text response.

    system_prompt  — shapes how the AI behaves (personality / task)
    user_message   — the thing we want the AI to respond to
    model          — Groq model ID
    max_tokens     — max length of the reply
    temperature    — 0 = very predictable, 1 = more creative
    """
    client = get_groq_client()

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user",   "content": user_message},
    ]

    completion = client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
    )

    return completion.choices[0].message.content


def generate_agent_response(
    agent: dict,
    user_message: str,
    chat_history: list = None,
    extra_context: str = "",
) -> str:
    """
    Generate a response from a specific agent, with optional conversation context.

    agent         — the agent dict from agents.py (must have 'system_prompt')
    user_message  — the user's latest message
    chat_history  — list of previous message dicts {"role": ..., "content": ...}
    extra_context — additional context injected into the system prompt
                    (used for live news headlines or user location)
    """
    client = get_groq_client()

    # Combine the agent's base personality with any extra context (e.g. live news)
    system = agent["system_prompt"]
    if extra_context:
        system = f"{system}\n\n{extra_context}"

    # Start with the agent's personality as the system message
    messages = [{"role": "system", "content": system}]

    # Append the last 6 turns of history so the agent has context
    if chat_history:
        for msg in chat_history[-6:]:
            # Only include user and assistant turns; skip error entries
            if msg.get("role") == "user":
                messages.append({"role": "user", "content": msg["content"]})
            elif msg.get("role") == "assistant":
                messages.append({"role": "assistant", "content": msg["content"]})

    # Finally, the current user message
    messages.append({"role": "user", "content": user_message})

    completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        max_tokens=512,
        temperature=0.8,  # slightly higher so each agent feels distinct
    )

    return completion.choices[0].message.content
