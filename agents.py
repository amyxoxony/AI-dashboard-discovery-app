"""Single dashboard assistant with optional OpenAI-generated replies."""

from __future__ import annotations

import json
import os
from typing import Any

import streamlit as st

from search import search_dashboards


ASSISTANT_DESCRIPTION = "Ask a business question and I’ll find relevant dashboards and explain why they may help."
ASSISTANT_INSTRUCTIONS = (
    "You are the BI Dashboard Assistant. Understand the user's business question, use only the supplied dashboard "
    "catalog matches, and explain which dashboard may help. Include relevant catalog evidence. If the matches are weak, "
    "ask one concise clarifying question. Never invent dashboard names, details, metrics, or URLs, and never claim to "
    "know live dashboard values or trends because no live dashboard data is available."
)
DEFAULT_MODEL = "gpt-6.2-sol"


def _setting(name: str, default: str = "") -> str:
    value = os.getenv(name, "").strip()
    if value:
        return value
    try:
        return str(st.secrets.get(name, default)).strip()
    except Exception:
        return default


def get_openai_client() -> Any | None:
    """Return an OpenAI client only when a key is configured."""
    api_key = _setting("OPENAI_API_KEY")
    if not api_key:
        return None
    try:
        from openai import OpenAI

        return OpenAI(api_key=api_key)
    except ImportError:
        return None


def _offline_answer(matches: list[dict[str, str]]) -> str:
    first = matches[0]
    return (
        f"The closest match is **{first['dashboard_name']}** in {first['department']}. "
        f"{first['reason']} I’ve included the matching dashboard links below."
    )


def respond(
    query: str,
    history: list[dict[str, str]],
) -> tuple[str, list[dict[str, str]], str | None]:
    """Return one assistant response, catalog-grounded matches, and an optional warning."""
    if not query.strip():
        return "Enter a question so I can help find a dashboard.", [], None

    matches = search_dashboards(query)
    if not matches:
        return (
            "I couldn’t find a close catalog match. Try naming a metric, department, or business area.",
            [],
            None,
        )

    client = get_openai_client()
    if client is None:
        return _offline_answer(matches), matches, None

    prior_messages = history[-8:]
    conversation = "\n".join(
        f"{message['role']}: {message['content']}" for message in prior_messages
    )
    prompt = (
        f"Previous conversation (if any):\n{conversation or '(none)'}\n\n"
        f"Current user question:\n{query}\n\n"
        "Catalog matches (the only source of dashboard facts):\n"
        f"{json.dumps(matches, ensure_ascii=False)}"
    )
    try:
        response = client.responses.create(
            model=_setting("OPENAI_MODEL", DEFAULT_MODEL),
            instructions=ASSISTANT_INSTRUCTIONS,
            input=prompt,
            store=False,
        )
        answer = response.output_text.strip()
        if answer:
            return answer, matches, None
        return (
            _offline_answer(matches),
            matches,
            "The model returned an empty response; showing a catalog-based answer.",
        )
    except Exception as exc:
        return (
            _offline_answer(matches),
            matches,
            f"AI response unavailable; showing the local catalog answer. ({exc})",
        )
