"""Language-model client for OpenAI-compatible chat-completions APIs.

Two providers are configured (pick one with --provider or LLM_PROVIDER in .env):

    groq        api.groq.com      key GROQ_API_KEY        (default; free tier)
    openrouter  openrouter.ai     key OPENROUTER_API_KEY  (pay as you go; same
                                                            openai/gpt-oss-20b model)

The agent loop (agent.py) uses four methods:

    turn = llm.call(system, tools)   -> Turn (reasoning, text, tool_calls, stop)
    llm.add_user(text)
    llm.add_assistant(turn)
    llm.add_tool_results([(call, output_json, is_error), ...])

API keys are read from environment variables, or from a `.env` file in the
project folder (GROQ_API_KEY=... / OPENROUTER_API_KEY=...). `.env` is git-ignored.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv(path: Path = Path(__file__).parent / ".env") -> None:
    """Minimal .env loader: KEY=value lines; real environment variables win."""
    if not path.is_file():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip().removeprefix("export ").strip()
        os.environ.setdefault(key, val.strip().strip('"').strip("'"))


_load_dotenv()

PROVIDERS = {
    "groq": {"url": "https://api.groq.com/openai/v1/chat/completions",
             "key_env": "GROQ_API_KEY", "model_env": "GROQ_MODEL",
             "signup": "https://console.groq.com"},
    "openrouter": {"url": "https://openrouter.ai/api/v1/chat/completions",
                   "key_env": "OPENROUTER_API_KEY", "model_env": "OPENROUTER_MODEL",
                   "signup": "https://openrouter.ai/keys"},
}
DEFAULT_PROVIDER = os.environ.get("LLM_PROVIDER", "groq").strip().lower() or "groq"
if DEFAULT_PROVIDER not in PROVIDERS:
    DEFAULT_PROVIDER = "groq"


def default_model(provider: str | None = None) -> str:
    cfg = PROVIDERS[provider or DEFAULT_PROVIDER]
    return os.environ.get(cfg["model_env"], "openai/gpt-oss-20b")


DEFAULT_MODEL = default_model()
GROQ_URL = PROVIDERS["groq"]["url"]


class LLMError(Exception):
    """The API could not be reached or returned something unusable."""


class QuotaExhausted(LLMError):
    """A daily (or otherwise long) rate limit was hit. Retrying now would only waste
    time, so the caller should stop and resume later."""


_LIMIT_HEADERS = ("x-ratelimit-limit-requests", "x-ratelimit-remaining-requests",
                  "x-ratelimit-limit-tokens", "x-ratelimit-remaining-tokens",
                  "x-ratelimit-reset-requests")


@dataclass
class ToolCall:
    id: str
    name: str
    input: dict


@dataclass
class Turn:
    reasoning: str = ""
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    stop: str = "end_turn"          # end_turn | tool_use | max_tokens
    model: str = ""
    usage: dict = field(default_factory=dict)


class ChatClient:
    """One conversation with an OpenAI-compatible chat-completions endpoint."""

    def __init__(self, model: str | None = None, timeout: int = 120, max_retries: int = 4,
                 provider: str | None = None):
        provider = (provider or DEFAULT_PROVIDER).lower()
        if provider not in PROVIDERS:
            raise LLMError(f"Unknown provider '{provider}'. Choose from {list(PROVIDERS)}.")
        cfg = PROVIDERS[provider]
        self.name, self.url = provider, cfg["url"]
        self.key = os.environ.get(cfg["key_env"], "").strip()
        if not self.key:
            raise LLMError(f"{cfg['key_env']} is not set. Put it in a .env file in the project "
                           f"folder ({cfg['key_env']}=...) or export it in your terminal. "
                           f"Get a key at {cfg['signup']}.")
        self.model = model or default_model(provider)
        self.timeout, self.max_retries = timeout, max_retries
        self.messages: list[dict] = []
        self.last_limits: dict = {}     # rate-limit headers from the latest response

    @staticmethod
    def _tools(schemas: list[dict]) -> list[dict]:
        return [{"type": "function", "function": {
            "name": s["name"], "description": s["description"],
            "parameters": s["input_schema"]}} for s in schemas]

    def _post(self, payload: dict) -> dict:
        body = json.dumps(payload).encode()
        for attempt in range(self.max_retries + 1):
            req = urllib.request.Request(self.url, data=body, headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.key}",
                "User-Agent": "expense-policy-agent/1.0"})
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    self.last_limits = {h: r.headers.get(h) for h in _LIMIT_HEADERS
                                        if r.headers.get(h) is not None}
                    data = json.loads(r.read())
                # OpenRouter can return HTTP 200 with an upstream error in the body.
                if "error" in data and not data.get("choices"):
                    err = data["error"] if isinstance(data["error"], dict) else {"message": data["error"]}
                    if attempt < self.max_retries:
                        time.sleep(2 ** (attempt + 1))
                        continue
                    raise LLMError(f"{self.name} error: {str(err.get('message'))[:300]}")
                return data
            except urllib.error.HTTPError as e:
                text = e.read().decode(errors="replace")
                if e.code == 429:                                  # free-tier rate limit
                    wait = float(e.headers.get("retry-after") or 2 ** (attempt + 1))
                    if "per day" in text or "(RPD)" in text or "(TPD)" in text or wait > 120:
                        raise QuotaExhausted(f"Groq daily limit reached: {text[:400]}") from e
                    if attempt < self.max_retries:
                        time.sleep(min(wait + 1, 90))
                        continue
                if e.code >= 500 and attempt < self.max_retries:
                    time.sleep(2 ** attempt)
                    continue
                if e.code == 400 and "tool_use_failed" in text:
                    # The model produced a malformed tool call; let the loop remind it.
                    return {"_tool_use_failed": text[:300]}
                if e.code == 401:
                    raise LLMError(f"{self.name} rejected the API key (401). "
                                   f"Check {PROVIDERS[self.name]['key_env']}.") from e
                if e.code == 402:                                  # OpenRouter: out of credit
                    raise QuotaExhausted(f"{self.name}: insufficient credit (402): {text[:300]}") from e
                raise LLMError(f"{self.name} HTTP {e.code}: {text[:300]}") from e
            except (urllib.error.URLError, TimeoutError) as e:
                if attempt < self.max_retries:
                    time.sleep(2 ** attempt)
                    continue
                raise LLMError(f"Cannot reach {self.name} ({e}).") from e
        raise LLMError(f"{self.name}: retries exhausted.")

    def call(self, system: str, tools: list[dict]) -> Turn:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}] + self.messages,
            "tools": self._tools(tools),
            "tool_choice": "auto",
            "temperature": 0,
            "max_completion_tokens": 4096,
        }
        if self.name == "openrouter":
            # Only route to hosts that honour every parameter (tools, temperature),
            # and report the cost of each request.
            payload["provider"] = {"require_parameters": True}
            payload["usage"] = {"include": True}
        data = self._post(payload)
        if "_tool_use_failed" in data:
            return Turn(text="(model produced a malformed tool call)", model=self.model)

        choice = data["choices"][0]
        msg = choice["message"]
        calls = []
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function", {})
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {"__unparseable__": fn.get("arguments")}
            calls.append(ToolCall(id=tc["id"], name=fn.get("name", ""),
                                  input=args if isinstance(args, dict) else {}))
        stop = "tool_use" if calls else (
            "max_tokens" if choice.get("finish_reason") == "length" else "end_turn")
        usage = data.get("usage", {})
        cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
        self.last_host = data.get("provider", "")     # OpenRouter: which host served it
        return Turn(reasoning=msg.get("reasoning") or "", text=msg.get("content") or "",
                    tool_calls=calls, stop=stop, model=data.get("model", self.model),
                    usage={"input": usage.get("prompt_tokens"),
                           "output": usage.get("completion_tokens"),
                           "cached": cached,
                           "cost": float(usage.get("cost") or 0.0)})

    last_host = ""

    def add_user(self, text: str) -> None:
        self.messages.append({"role": "user", "content": text})

    def add_assistant(self, turn: Turn) -> None:
        m: dict = {"role": "assistant", "content": turn.text or ""}
        if turn.tool_calls:
            m["tool_calls"] = [{"id": c.id, "type": "function", "function": {
                "name": c.name, "arguments": json.dumps(c.input)}} for c in turn.tool_calls]
        self.messages.append(m)

    def add_tool_results(self, results: list[tuple[ToolCall, str, bool]]) -> None:
        for call, content, _is_err in results:
            self.messages.append({"role": "tool", "tool_call_id": call.id, "content": content})


GroqClient = ChatClient   # name used by the mini project
