"""AI layer: step-by-step solutions and plain-language explanations.

Works with any OpenAI-compatible provider. Free options:
  - Google Gemini (free tier)  -> AI_PROVIDER=gemini
  - Groq (free tier)           -> AI_PROVIDER=groq
  - Ollama (free, offline)     -> AI_PROVIDER=ollama
"""
import json
import os
import re

from openai import OpenAI

PROVIDERS = {
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-3.8-flash"),
    "groq": ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
    "ollama": ("http://localhost:11434/v1", "qwen2.5:7b"),
}

PROVIDER = os.getenv("AI_PROVIDER", "gemini").lower()
BASE_URL, DEFAULT_MODEL = PROVIDERS.get(PROVIDER, PROVIDERS["gemini"])
BASE_URL = os.getenv("AI_BASE_URL", BASE_URL)
MODEL = os.getenv("AI_MODEL", DEFAULT_MODEL)
API_KEY = os.getenv("AI_API_KEY") or ("ollama" if PROVIDER == "ollama" else None)

_client = None

LEVELS = {
    "beginner": "a high-school student seeing this for the first time. Use everyday analogies, no jargon unless you define it.",
    "student": "a first-year university student. Be clear and precise, define key terms briefly.",
    "expert": "a mathematician. Be concise and rigorous.",
}


def enabled() -> bool:
    return bool(API_KEY)


def _client_():
    global _client
    if _client is None:
        _client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    return _client


def _ask(system: str, user: str, max_tokens: int = 2000) -> dict:
    resp = _client_().chat.completions.create(
        model=MODEL,
        max_tokens=max_tokens,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
    )
    text = resp.choices[0].message.content or ""
    match = re.search(r"\{.*\}", text, re.S)  # tolerate extra text / ```json fences
    return json.loads(match.group(0) if match else text)


def solve_steps(question: str, level: str, hint: str | None = None) -> dict:
    system = (
        "You are Euler, a patient maths tutor. Solve the problem step by step for "
        f"{LEVELS.get(level, LEVELS['student'])}\n"
        "Reply ONLY with JSON of this shape:\n"
        '{"steps":[{"title":"short title","explanation":"plain-language why",'
        '"latex":"the maths for this step in LaTeX (no $ signs)"}],'
        '"final_answer":"answer in plain SymPy syntax, e.g. x**2/2 or 2, -3 for multiple roots",'
        '"intuition":"one or two sentences on the big idea"}\n'
        "One idea per step. Explain WHY each step works, not just what. "
        "Escape backslashes in LaTeX properly for JSON (e.g. \\\\frac)."
    )
    user = question if not hint else f"{question}\n\nThe verified correct answer is: {hint}. Make your steps reach exactly this."
    return _ask(system, user)


def explain_concept(question: str, level: str) -> dict:
    system = (
        "You are Euler, a maths tutor who makes complex ideas simple. Explain the concept for "
        f"{LEVELS.get(level, LEVELS['student'])}\n"
        "Reply ONLY with JSON of this shape:\n"
        '{"title":"concept name",'
        '"intuition":"the big idea in 2-3 plain sentences",'
        '"analogy":"a real-world analogy",'
        '"formal":"the formal definition or key formula in LaTeX (no $ signs)",'
        '"example":{"problem":"a short worked example","steps":[{"explanation":"...","latex":"..."}]},'
        '"prerequisites":["topics to know first"],'
        '"practice":"one practice question for the reader"}\n'
        "Escape backslashes in LaTeX properly for JSON (e.g. \\\\frac)."
    )
    return _ask(system, question, max_tokens=2500)
