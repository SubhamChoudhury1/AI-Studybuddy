# -*- coding: utf-8 -*-

"""
AI Engine — wraps an OpenAI-compatible API.
Supports Groq, OpenAI, Anthropic (via OpenAI-compat), and Google Gemini (via OpenAI-compat).
All prompt templates live here so the rest of the app stays clean.
"""

import os
import textwrap

try:
    from openai import OpenAI
    _OPENAI_AVAILABLE = True
except ImportError:
    _OPENAI_AVAILABLE = False


# ---------------------------------------------------------------------------
# Provider detection
# ---------------------------------------------------------------------------

PROVIDER_GROQ      = "groq"
PROVIDER_OPENAI    = "openai"
PROVIDER_ANTHROPIC = "anthropic"
PROVIDER_GOOGLE    = "google"

PROVIDER_BASE_URLS = {
    PROVIDER_GROQ:      "https://api.groq.com/openai/v1",
    PROVIDER_OPENAI:    "https://api.openai.com/v1",
    PROVIDER_ANTHROPIC: "https://api.anthropic.com/v1",
    PROVIDER_GOOGLE:    "https://generativelanguage.googleapis.com/v1beta/openai",
}

PROVIDER_MODELS: dict[str, list[str]] = {
    PROVIDER_GROQ: [
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
        "qwen/qwen3.6-27b",
        "groq/compound",
        "groq/compound-mini",
    ],
    PROVIDER_OPENAI: [
        "gpt-4o",
        "gpt-4o-mini",
        "gpt-4-turbo",
        "gpt-3.5-turbo",
    ],
    PROVIDER_ANTHROPIC: [
        "claude-opus-4-5",
        "claude-sonnet-4-5",
        "claude-haiku-4-5",
        "claude-3-5-sonnet-20241022",
        "claude-3-5-haiku-20241022",
    ],
    PROVIDER_GOOGLE: [
        "models/gemini-2.5-pro",
        "models/gemini-2.5-flash",
        "models/gemini-2.5-flash-lite",
        "models/gemini-3-flash-preview",
        "models/gemini-3.1-pro-preview",
        "models/gemini-3.1-flash-lite",
        "models/gemini-3.5-flash",
        "models/gemini-3.5-flash-lite",
        "models/gemini-3.6-flash",
        "models/gemini-3.7-flash",
    ],
}


def detect_provider(api_key: str) -> str:
    """
    Infer the provider from the API key prefix.
    Falls back to Groq (original default) if unrecognised.
    """
    key = (api_key or "").strip()
    if key.startswith("sk-ant-"):
        return PROVIDER_ANTHROPIC
    if key.startswith("sk-"):
        return PROVIDER_OPENAI
    if key.startswith("AIza"):
        return PROVIDER_GOOGLE
    # gsk_ is Groq, anything else also defaults to Groq
    return PROVIDER_GROQ


# ---------------------------------------------------------------------------
# Prompt templates
# ---------------------------------------------------------------------------

_EXPLAIN_PROMPT = textwrap.dedent("""\
    You are a friendly and knowledgeable study tutor.
    Explain the following topic to a student in simple, clear language.
    Use analogies, examples, and bullet points where helpful.
    Keep the explanation concise but thorough (around 200–300 words).

    Topic: {topic}
""")

_SUMMARIZE_PROMPT = textwrap.dedent("""\
    You are an expert study assistant.
    Read the following notes and produce a clean, structured summary.
    - Use bullet points for key facts.
    - Highlight the most important concepts.
    - Keep the summary to about 150–200 words.

    Notes:
    {notes}
""")

_QUIZ_PROMPT = textwrap.dedent("""\
    You are a quiz generator for students.
    Based on the topic or notes below, generate exactly {count} multiple-choice questions.

    Format each question EXACTLY like this (no extra text before or after):
    Q: <question text>
    A) <option>
    B) <option>
    C) <option>
    D) <option>
    Answer: <letter>

    Separate each question with a blank line.

    Topic/Notes:
    {content}
""")

_FLASHCARD_PROMPT = textwrap.dedent("""\
    You are a flashcard creator for students.
    Based on the topic or notes below, generate exactly {count} flashcards.

    Format each flashcard EXACTLY like this (no extra text before or after):
    FRONT: <term or question>
    BACK: <definition or answer>

    Separate each flashcard with a blank line.

    Topic/Notes:
    {content}
""")


# ---------------------------------------------------------------------------
# Engine class
# ---------------------------------------------------------------------------

class AIEngine:
    """Thin wrapper around an OpenAI-compatible API (Groq, OpenAI, Anthropic, Google)."""

    DEFAULT_MODEL = "llama-3.3-70b-versatile"

    def __init__(self, api_key: str | None = None, model: str = DEFAULT_MODEL, provider: str | None = None):
        if not _OPENAI_AVAILABLE:
            raise ImportError(
                "openai is not installed.\n"
                "Run:  pip install openai"
            )

        key = (api_key or "").strip() or os.getenv("GROQ_API_KEY") or os.getenv("OPENAI_API_KEY")
        if not key:
            raise ValueError(
                "No API key found.\n"
                "Enter your API key in the sidebar or set the GROQ_API_KEY environment variable."
            )

        self._provider = provider or detect_provider(key)
        base_url = PROVIDER_BASE_URLS[self._provider]

        self._client = OpenAI(api_key=key, base_url=base_url, timeout=120.0)
        self._model  = model

    # ------------------------------------------------------------------
    # Internal helper
    # ------------------------------------------------------------------

    def _ask(self, prompt: str):
        """Stream the response, yielding text chunks as they arrive."""
        stream = self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": "user", "content": prompt}],
            stream=True,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    def explain(self, topic: str):
        """Stream a plain-language explanation of *topic*."""
        yield from self._ask(_EXPLAIN_PROMPT.format(topic=topic))

    def summarize(self, notes: str):
        """Stream a structured summary of *notes*."""
        yield from self._ask(_SUMMARIZE_PROMPT.format(notes=notes))

    def generate_quiz(self, content: str, count: int = 5) -> list[dict]:
        """
        Return a list of quiz question dicts:
        {
            "question": str,
            "options": {"A": str, "B": str, "C": str, "D": str},
            "answer": str   # letter, e.g. "B"
        }
        """
        raw = "".join(self._ask(_QUIZ_PROMPT.format(content=content, count=count)))
        return _parse_quiz(raw)

    def generate_flashcards(self, content: str, count: int = 5) -> list[dict]:
        """
        Return a list of flashcard dicts:
        {"front": str, "back": str}
        """
        raw = "".join(self._ask(_FLASHCARD_PROMPT.format(content=content, count=count)))
        return _parse_flashcards(raw)


# ---------------------------------------------------------------------------
# Parsers
# ---------------------------------------------------------------------------

def _parse_quiz(raw: str) -> list[dict]:
    """Parse the structured quiz output from the model."""
    questions = []
    blocks = [b.strip() for b in raw.split("\n\n") if b.strip()]

    for block in blocks:
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        q = {"question": "", "options": {}, "answer": ""}

        for line in lines:
            if line.startswith("Q:"):
                q["question"] = line[2:].strip()
            elif line.startswith(("A)", "B)", "C)", "D)")):
                letter = line[0]
                q["options"][letter] = line[2:].strip()
            elif line.lower().startswith("answer:"):
                q["answer"] = line.split(":", 1)[1].strip().upper()

        if q["question"] and q["options"] and q["answer"]:
            questions.append(q)

    return questions


def _parse_flashcards(raw: str) -> list[dict]:
    """Parse the structured flashcard output from the model."""
    cards = []
    blocks = [b.strip() for b in raw.split("\n\n") if b.strip()]

    for block in blocks:
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        card = {"front": "", "back": ""}

        for line in lines:
            if line.upper().startswith("FRONT:"):
                card["front"] = line.split(":", 1)[1].strip()
            elif line.upper().startswith("BACK:"):
                card["back"] = line.split(":", 1)[1].strip()

        if card["front"] and card["back"]:
            cards.append(card)

    return cards
