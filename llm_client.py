"""One place that talks to the LLM API (used by every task)."""
import os
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("BASE_URL", "").rstrip("/")
API_KEY = os.getenv("API_KEY", "")
CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-5.6-luna")


def _chat_url():
    # BASE_URL can be the full chat URL or just the base
    if BASE_URL.endswith("/chat/completions"):
        return BASE_URL
    return f"{BASE_URL}/chat/completions"


def chat_with_usage(messages):
    """Send a list of messages. Returns (reply_text, usage_dict).

    `messages` can also be a plain string (it becomes one user message).
    Errors are NOT hidden here: the caller decides what to do with them.
    """
    if not BASE_URL or not API_KEY:
        raise ValueError("BASE_URL or API_KEY is missing. Check your .env file.")
    if isinstance(messages, str):
        messages = [{"role": "user", "content": messages}]

    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    body = {"model": CHAT_MODEL, "messages": messages}
    r = requests.post(_chat_url(), headers=headers, json=body, timeout=60)
    r.raise_for_status()                                  # error on 4xx/5xx
    data = r.json()
    text = data["choices"][0]["message"]["content"].strip()
    return text, data.get("usage", {})                    # usage = token counts


def chat(messages):
    """Same as chat_with_usage but returns only the text."""
    return chat_with_usage(messages)[0]


def friendly_error(e):
    """Turn an exception into a short readable message (same idea as Week 2)."""
    if isinstance(e, requests.exceptions.Timeout):
        return "timeout"
    if isinstance(e, requests.exceptions.ConnectionError):
        return "connection failed"
    if isinstance(e, requests.exceptions.HTTPError):
        code = e.response.status_code
        if code == 401:
            return "invalid API key"
        if code == 429:
            return "too many requests"
        return f"HTTP {code}"
    return str(e)