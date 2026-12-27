"""Declarative adapters: an API described as data, not code.

A registry entry says how to call an endpoint — path, auth header, a request
template with ``{{placeholders}}`` and where the answer sits in the response —
and :class:`TemplateProvider` interprets it. Common API styles are presets;
anything else is a full ``template``. Discovery writes these specs (and can
draft them for unknown APIs), so a new provider never needs new code, and no
generated code is ever executed.

Placeholders
    {{messages}}        [{"role", "content"}] for every message
    {{chat_messages}}   the same without system messages (Anthropic style)
    {{system}}          system messages joined, or dropped when absent
    {{gemini_contents}} [{"role": "user"|"model", "parts": [{"text"}]}]
    {{gemini_system}}   {"parts": [{"text": system}]}, or dropped
    {{prompt}}          the last user message; {{prompt_url}} URL-encoded
    {{model}} {{temperature}} {{max_tokens}}
A string that is exactly one placeholder is replaced by the value itself
(lists stay lists); ``{{max_tokens|1024}}`` supplies a default; a value that is
missing is dropped from the body.
"""
from __future__ import annotations

import asyncio
import copy
import os
import re
from typing import Any
from urllib.parse import quote, urlsplit

import httpx

from .models import ChatRequest
from .providers import Completion, Provider, ProviderError, _plain_content

PLACEHOLDERS = {
    "messages", "chat_messages", "system", "gemini_contents", "gemini_system",
    "prompt", "prompt_url", "model", "temperature", "max_tokens",
}
_TOKEN = re.compile(r"\{\{\s*([a-z_]+)\s*(?:\|([^}]*))?\}\}")
_FULL = re.compile(r"^\{\{\s*([a-z_]+)\s*(?:\|([^}]*))?\}\}$")
_HEADER_NAME = re.compile(r"^[A-Za-z0-9-]{1,64}$")
_FORBIDDEN_HEADERS = {"authorization", "host", "cookie", "x-api-key", "x-goog-api-key", "content-length"}
MAX_RESPONSE_BYTES = 4 * 1024 * 1024

_REASONING_FALLBACKS = ["choices.0.message.content", "choices.0.message.reasoning",
                        "choices.0.message.reasoning_content"]

PRESETS: dict[str, dict[str, Any]] = {
    "openai-chat": {
        "method": "POST",
        "path": "/chat/completions",
        "body": {"model": "{{model}}", "messages": "{{messages}}", "temperature": "{{temperature}}",
                 "max_tokens": "{{max_tokens}}", "stream": False},
        "response": {"content_path": _REASONING_FALLBACKS, "model_path": "model"},
        "models": {"path": "/models", "ids_path": "data.*.id"},
    },
    "anthropic-messages": {
        "method": "POST",
        "path": "/messages",
        "auth_header": {"name": "x-api-key", "format": "{key}"},
        "headers": {"anthropic-version": "2023-06-01"},
        "body": {"model": "{{model}}", "system": "{{system}}", "messages": "{{chat_messages}}",
                 "max_tokens": "{{max_tokens|1024}}", "temperature": "{{temperature}}"},
        "response": {"content_path": ["content.0.text"], "model_path": "model"},
        "models": {"path": "/models", "ids_path": "data.*.id"},
    },
    "gemini": {
        "method": "POST",
        "path": "/models/{{model}}:generateContent",
        "auth_header": {"name": "x-goog-api-key", "format": "{key}"},
        "body": {"contents": "{{gemini_contents}}", "systemInstruction": "{{gemini_system}}",
                 "generationConfig": {"temperature": "{{temperature}}", "maxOutputTokens": "{{max_tokens}}"}},
        "response": {"content_path": ["candidates.0.content.parts.0.text"], "model_path": "modelVersion"},
        "models": {"path": "/models", "ids_path": "models.*.name", "strip_prefix": "models/"},
    },
    "ollama-chat": {
        "method": "POST",
        "path": "/api/chat",
        "body": {"model": "{{model}}", "messages": "{{messages}}", "stream": False,
                 "options": {"temperature": "{{temperature}}", "num_predict": "{{max_tokens}}"}},
        "response": {"content_path": ["message.content"], "model_path": "model"},
        "models": {"path": "/api/tags", "ids_path": "models.*.name"},
    },
    "cohere-v2": {
        "method": "POST",
        "path": "/v2/chat",
        "body": {"model": "{{model}}", "messages": "{{messages}}", "temperature": "{{temperature}}",
                 "max_tokens": "{{max_tokens}}"},
        "response": {"content_path": ["message.content.0.text"]},
        "models": {"path": "/v1/models", "ids_path": "models.*.name"},
    },
    "text-get": {
        "method": "GET",
        "path": "/{{prompt_url}}",
        "query": {"model": "{{model}}"},
        "response": {"type": "text"},
    },
}

# Order discovery tries presets in when nothing says which one an endpoint speaks.
PROBE_ORDER = ["openai-chat", "anthropic-messages", "gemini", "ollama-chat", "cohere-v2"]

# models.dev "npm" field → preset.
NPM_PRESETS = {
    "@ai-sdk/openai-compatible": "openai-chat", "@ai-sdk/openai": "openai-chat",
    "@ai-sdk/groq": "openai-chat", "@ai-sdk/xai": "openai-chat", "@ai-sdk/deepinfra": "openai-chat",
    "@ai-sdk/togetherai": "openai-chat", "@ai-sdk/cerebras": "openai-chat",
    "@ai-sdk/perplexity": "openai-chat", "@openrouter/ai-sdk-provider": "openai-chat",
    "@ai-sdk/anthropic": "anthropic-messages", "@ai-sdk/google": "gemini", "@ai-sdk/cohere": "cohere-v2",
}


# ---------------------------------------------------------------------------
# validation
# ---------------------------------------------------------------------------

def _placeholders_in(value: Any) -> set[str]:
    if isinstance(value, str):
        return {m.group(1) for m in _TOKEN.finditer(value)}
    if isinstance(value, dict):
        return set().union(*(_placeholders_in(v) for v in value.values())) if value else set()
    if isinstance(value, list):
        return set().union(*(_placeholders_in(v) for v in value)) if value else set()
    return set()


def resolve_template(entry: dict[str, Any]) -> dict[str, Any]:
    """The effective template: preset merged with the entry's overrides."""
    adapter = entry.get("adapter", "openai-chat")
    base = copy.deepcopy(PRESETS.get(adapter, {}))
    for key, value in (entry.get("template") or {}).items():
        base[key] = copy.deepcopy(value)
    return base


def validate_template(template: Any) -> list[str]:
    if not isinstance(template, dict):
        return ["template must be an object"]
    errors: list[str] = []
    if template.get("method", "POST") not in ("GET", "POST"):
        errors.append("template.method must be GET or POST")
    path = template.get("path")
    if not isinstance(path, str) or not path.startswith("/") or "://" in path or ".." in path or "?" in path:
        errors.append("template.path must start with / (no scheme, '..' or query)")
    unknown = _placeholders_in([template.get("path"), template.get("query"), template.get("body")]) - PLACEHOLDERS
    if unknown:
        errors.append(f"unknown placeholders: {', '.join(sorted(unknown))}")
    for field in ("query", "headers"):
        value = template.get(field, {})
        if not isinstance(value, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in value.items()):
            errors.append(f"template.{field} must map strings to strings")
    headers = template.get("headers") or {}
    if isinstance(headers, dict):
        for name in headers:
            if not _HEADER_NAME.match(name) or name.lower() in _FORBIDDEN_HEADERS:
                errors.append(f"header {name!r} not allowed (credentials go in auth/auth_header)")
            elif _placeholders_in(headers[name]):
                errors.append(f"header {name!r} cannot use placeholders")
    auth_header = template.get("auth_header")
    if auth_header is not None:
        if not (isinstance(auth_header, dict) and isinstance(auth_header.get("name"), str)
                and _HEADER_NAME.match(auth_header["name"]) and auth_header["name"].lower() not in ("host", "cookie")
                and isinstance(auth_header.get("format"), str) and "{key}" in auth_header["format"]):
            errors.append('auth_header must be {"name": "<header>", "format": "...{key}..."}')
    response = template.get("response")
    if not isinstance(response, dict):
        errors.append("template.response is required")
    elif response.get("type", "json") == "json":
        paths = response.get("content_path")
        if isinstance(paths, str):
            paths = [paths]
        if not isinstance(paths, list) or not paths or not all(isinstance(p, str) and p for p in paths):
            errors.append("template.response.content_path must be a path or a list of paths")
    elif response.get("type") != "text":
        errors.append('template.response.type must be "json" or "text"')
    models = template.get("models")
    if models is not None and not (isinstance(models, dict) and isinstance(models.get("path"), str)
                                   and models["path"].startswith("/") and isinstance(models.get("ids_path"), str)):
        errors.append('template.models must be {"path": "/...", "ids_path": "..."}')
    return errors


# ---------------------------------------------------------------------------
# rendering and parsing
# ---------------------------------------------------------------------------

def build_context(request: ChatRequest, model: str) -> dict[str, Any]:
    messages = [{"role": m.role, "content": _plain_content(m.content)} for m in request.messages]
    chat = [{"role": "assistant" if m["role"] == "assistant" else "user", "content": m["content"]}
            for m in messages if m["role"] != "system"]
    system = "\n\n".join(m["content"] for m in messages if m["role"] == "system") or None
    prompt = next((m["content"] for m in reversed(messages) if m["role"] == "user"), messages[-1]["content"])
    return {
        "messages": messages,
        "chat_messages": chat or [{"role": "user", "content": prompt}],
        "system": system,
        "gemini_contents": [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
                            for m in chat] or [{"role": "user", "parts": [{"text": prompt}]}],
        "gemini_system": {"parts": [{"text": system}]} if system else None,
        "prompt": prompt,
        "prompt_url": quote(prompt, safe=""),
        "model": model,
        "temperature": request.temperature,
        "max_tokens": request.max_tokens,
    }


def _default(raw: str | None) -> Any:
    if raw is None:
        return None
    raw = raw.strip()
    if re.fullmatch(r"-?\d+", raw):
        return int(raw)
    if re.fullmatch(r"-?\d+\.\d+", raw):
        return float(raw)
    return raw


_DROP = object()


def render(value: Any, ctx: dict[str, Any], *, url: bool = False) -> Any:
    if isinstance(value, str):
        full = _FULL.match(value)
        if full and not url:
            result = ctx.get(full.group(1))
            if result is None:
                result = _default(full.group(2))
            return _DROP if result is None else result

        def sub(match: re.Match) -> str:
            name = match.group(1)
            result = ctx.get(name)
            if result is None:
                result = _default(match.group(2))
            text = "" if result is None else str(result)
            if url and name not in ("prompt_url",):
                text = quote(text, safe="/:@-._~")
            return text
        return _TOKEN.sub(sub, value)
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            rendered = render(item, ctx, url=url)
            if rendered is not _DROP:
                out[key] = rendered
        return out
    if isinstance(value, list):
        return [r for r in (render(item, ctx, url=url) for item in value) if r is not _DROP]
    return value


def get_path(data: Any, path: str) -> Any:
    """'choices.0.message.content'; '*' maps over a list ('data.*.id')."""
    parts = path.split(".") if path else []
    for index, part in enumerate(parts):
        if part == "*":
            if not isinstance(data, list):
                return None
            rest = ".".join(parts[index + 1:])
            return [v for v in (get_path(item, rest) for item in data) if v is not None]
        if isinstance(data, list) and re.fullmatch(r"\d+", part):
            i = int(part)
            data = data[i] if i < len(data) else None
        elif isinstance(data, dict):
            data = data.get(part)
        else:
            return None
        if data is None:
            return None
    return data


# ---------------------------------------------------------------------------
# provider
# ---------------------------------------------------------------------------

_ENV_REF = re.compile(r"\$\{([A-Z][A-Z0-9_]*)\}")


def expand_base_url(base_url: str, env: dict[str, str] | os._Environ | None = None) -> str | None:
    """Fill ${VAR} references; None when a referenced variable is unset."""
    env = os.environ if env is None else env
    missing = [name for name in _ENV_REF.findall(base_url) if not env.get(name)]
    if missing:
        return None
    return _ENV_REF.sub(lambda m: quote(env[m.group(1)], safe=""), base_url).rstrip("/")


class TemplateProvider(Provider):
    """Calls any endpoint described by a template; fails over across its models."""

    timeout = 90

    def __init__(
        self,
        name: str,
        base_url: str,
        template: dict[str, Any],
        models: list[str],
        *,
        api_key: str | None = None,
        smartness: int = 30,
        shared: bool = True,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.template = template
        self.models = list(models)
        self.default_model = self.models[0] if self.models else "auto"
        self.api_key = api_key
        self.smartness = smartness
        self.shared = shared
        self.extra_headers = dict(headers or {})
        self.host = urlsplit(self.base_url).netloc

    def _headers(self) -> dict[str, str]:
        headers = {**self.extra_headers, **(self.template.get("headers") or {})}
        if self.api_key:
            auth = self.template.get("auth_header") or {"name": "Authorization", "format": "Bearer {key}"}
            headers[auth["name"]] = auth["format"].replace("{key}", self.api_key)
        return headers

    async def _request(self, method: str, url: str, *, params: dict | None = None, body: Any = None) -> httpx.Response:
        try:
            # httpx follows no redirects by default: a key never leaves this host.
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.request(method, url, params=params or None,
                                                json=body if method == "POST" else None, headers=self._headers())
        except httpx.HTTPError as error:
            raise ProviderError(f"{self.name} request failed: {error!r}") from error
        status = response.status_code
        if status == 429:
            raise ProviderError(f"{self.name} is rate limited (429)", status=429, rate_limited=True)
        if 300 <= status < 400:
            raise ProviderError(f"{self.name} redirected (HTTP {status}); not followed", status=status)
        if len(response.content) > MAX_RESPONSE_BYTES:
            raise ProviderError(f"{self.name} response too large")
        if status >= 400:
            raise ProviderError(f"{self.name} HTTP {status}: {response.text[:300]}", status=status)
        return response

    async def list_models(self) -> list[str]:
        spec = self.template.get("models")
        if not spec:
            return []
        response = await self._request("GET", self.base_url + spec["path"])
        try:
            ids = get_path(response.json(), spec["ids_path"]) or []
        except ValueError as error:
            raise ProviderError(f"{self.name} /models returned non-JSON") from error
        prefix = spec.get("strip_prefix") or ""
        return [i[len(prefix):] if prefix and i.startswith(prefix) else i for i in ids if isinstance(i, str)]

    async def complete_with(self, request: ChatRequest, model: str) -> Completion:
        ctx = build_context(request, model)
        t = self.template
        url = self.base_url + render(t["path"], ctx, url=True)
        params = render(t.get("query") or {}, ctx)
        body = render(t.get("body"), ctx) if t.get("method", "POST") == "POST" else None
        response = await self._request(t.get("method", "POST"), url, params=params, body=body)
        spec = t["response"]
        if spec.get("type") == "text":
            content, served = response.text.strip(), model
        else:
            try:
                payload = response.json()
            except ValueError as error:
                raise ProviderError(f"{self.name} returned non-JSON: {response.text[:200]}") from error
            paths = spec["content_path"] if isinstance(spec["content_path"], list) else [spec["content_path"]]
            content = ""
            for path in paths:
                value = get_path(payload, path)
                text = _plain_content(value) if isinstance(value, list) else (value if isinstance(value, str) else "")
                if text:
                    content = text
                    break
            served = get_path(payload, spec["model_path"]) if spec.get("model_path") else None
            served = served if isinstance(served, str) else model
        if not content:
            raise ProviderError(f"{self.name}/{model} returned an empty completion")
        return Completion(content, served, self.name)

    async def complete(self, request: ChatRequest, model: str | None = None) -> Completion:
        candidates = [model] if model else list(self.models)
        last: ProviderError | None = None
        all_rate_limited = True
        for candidate in candidates:
            try:
                return await self.complete_with(request, candidate)
            except ProviderError as error:
                last = error
                all_rate_limited &= error.rate_limited
            await asyncio.sleep(0.2)
        raise ProviderError(f"{self.name} failed: {last}", rate_limited=bool(candidates) and all_rate_limited,
                            status=last.status if last else 0) from last
