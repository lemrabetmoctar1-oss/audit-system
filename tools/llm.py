"""
LLM Client for all agents.
Connects to OpenRouter API (free tier models).
Each agent uses this to make LLM calls.
"""

from openai import OpenAI
from config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, MODELS


def get_client() -> OpenAI:
    """Create an OpenAI-compatible client pointed at OpenRouter."""
    return OpenAI(
        api_key=OPENROUTER_API_KEY,
        base_url=OPENROUTER_BASE_URL,
    )


def call_llm(
    agent_name: str,
    system_prompt: str,
    user_message: str,
    model: str = None,
    max_tokens: int = 4096,
    temperature: float = 0.1,
) -> str:
    """
    Make an LLM call for a specific agent.
    """
    client = get_client()
    model = model or MODELS.get(agent_name, "google/gemini-2.0-flash-001")

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        max_tokens=max_tokens,
        temperature=temperature,
    )

    return response.choices[0].message.content


def call_llm_json(
    agent_name: str,
    system_prompt: str,
    user_message: str,
    model: str = None,
) -> str:
    """
    Make an LLM call that expects JSON output.
    """
    client = get_client()
    model = model or MODELS.get(agent_name, "google/gemini-2.0-flash-001")

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        max_tokens=4096,
        temperature=0.1,
        response_format={"type": "json_object"},
    )

    return response.choices[0].message.content
