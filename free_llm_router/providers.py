from __future__ import annotations

import asyncio
import json
import re
import time
import uuid
from dataclasses import dataclass
from typing import Any

import httpx

from .models import ChatRequest


class ProviderError(RuntimeError):
    """A provider did not produce a usable completion."""

    def __init__(self, message: str = "", *, status: int = 0, rate_limited: bool = False) -> None:
        super().__init__(message)
        self.status = status
        self.rate_limited = rate_limited


def _plain_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(str(part.get("text", "")) for part in content if isinstance(part, dict))
    return ""


def _messages(request: ChatRequest) -> list[dict[str, str]]:
    return [
        {"role": message.role, "content": _plain_content(message.content)}
        for message in request.messages
    ]


def _last_user_message(request: ChatRequest) -> str:
    for message in reversed(request.messages):
        if message.role == "user":
            return _plain_content(message.content)
    return _plain_content(request.messages[0].content)


@dataclass(frozen=True)
class Completion:
    content: str
    model: str
    provider: str


class Provider:
    """A cloud completion provider.

    ``smartness`` ranks providers; higher values run first ("smarter"),
    lower values are used only as fallback when the smarter providers fail.
    """
    name: str
    default_model: str
    smartness: int = 0
    # False for a provider whose 429s must not cool it down for everyone else.
    shared: bool = True

    async def complete(self, request: ChatRequest, model: str | None = None) -> Completion:
        raise NotImplementedError

    async def probe(self) -> tuple[bool, float, str, str]:
        """Lightweight health check: send ``2+2?`` and return (alive, latency_ms, model, error)."""
        start = time.monotonic()
        try:
            request = ChatRequest(
                messages=[{"role": "user", "content": "What is 2+2? Reply with just the number."}],
                max_tokens=20,
            )
            completion = await self.complete(request)
            latency = (time.monotonic() - start) * 1000
            return True, latency, completion.model, ""
        except Exception as error:
            latency = (time.monotonic() - start) * 1000
            return False, latency, "", str(error)


def _clean_repeated(raw: str) -> str:
    """Gemini streams the same answer several times; keep one copy.

    Finds the longest substring that repeats immediately after itself and
    returns a single copy. Falls back to trimming whitespace.
    """
    text = raw.strip()
    n = len(text)
    if n > 2000:
        # The exhaustive search below is roughly quadratic and runs on the event
        # loop; on long answers it blocked the server for minutes. Long inputs
        # use linear-time checks for the two shapes Gemini actually produces.
        return _strip_gemini_artifacts(_dedupe_long(text))
    best: str | None = None
    best_len = 0
    for i in range(n):
        max_len = min((n - i) // 2, 6000)
        for length in range(max_len, 0, -1):
            if text[i:i + length] == text[i + length:i + 2 * length]:
                if length > best_len:
                    best_len = length
                    best = text[i:i + length]
                break
    result = best if best is not None else text
    return _strip_gemini_artifacts(result)


def _dedupe_long(text: str) -> str:
    """Linear-time dedupe for long Gemini bodies.

    1. Exact copies ("AAAA"): the smallest period from the KMP prefix function.
    2. Cumulative stream snapshots ("A1 A1A2 A1A2A3"): the final snapshot starts
       at the last occurrence of the answer's opening characters.
    """
    n = len(text)
    pi = [0] * n
    for i in range(1, n):
        k = pi[i - 1]
        while k and text[i] != text[k]:
            k = pi[k - 1]
        if text[i] == text[k]:
            k += 1
        pi[i] = k
    period = n - pi[-1]
    if period < n and n % period == 0:
        return text[:period]
    # Snapshots restart with the same opening; the longest one is the full answer
    # (the stream can end on a partial snapshot, so "last" isn't always "full").
    head = text[:20]
    if text.count(head) > 1:
        snaps = [head + seg for seg in text.split(head)[1:]]
        full = max(snaps, key=len)
        # genuine snapshots (not a phrase that recurs); Gemini may revise the tail of a partial one
        if all(full.startswith(s[:max(20, int(len(s) * 0.8))]) for s in snaps):
            return full
    return text


def _strip_gemini_artifacts(text: str) -> str:
    """Remove Gemini's code-runner annotation fenced blocks.

    Gemini wraps executed-code output in fences with ``?code_`` URL markers
    (e.g. `` ```python?code_reference``` ``). Prefer the plain prose answer,
    dropping those annotation blocks but keeping a plain ``text``/``stdout``
    result when it is the whole answer.
    """
    if not text:
        return text
    annotation = re.compile(
        r"```[^`\n]*\?[^`\n]*code_[a-z_]+[^\n]*\n[\s\S]*?```", re.DOTALL
    )
    stripped = annotation.sub("", text)
    stripped = re.sub(r"\n{3,}", "\n\n", stripped)
    stripped = stripped.strip()
    if stripped:
        return stripped
    fence = re.compile(r"```(?:text|stdout)?[^`\n]*\n[\s\S]*?```", re.DOTALL)
    return fence.sub("", text).strip()


class GeminiProvider(Provider):
    """Google Gemini's anonymous web endpoint.

    Gemini's web app exposes an undocumented streaming RPC that works for
    anonymous, not-logged-in users. Replicating the browser handshake — the
    ``_reqid``/``f.sid`` query parameters and the ``x-goog-ext-*`` JSPB headers
    carrying fresh random UUIDs — is enough to get answers with no API key or
    login. The gemini-proxy approach, completed with those headers/params.
    """
    name = "gemini"
    default_model = "gemini-2.5-flash"
    smartness = 100

    _BASE = "https://gemini.google.com"
    _ENDPOINT = "/_/BardChatUi/data/assistant.lamda.BardFrontendService/StreamGenerate"
    _USER_AGENT = (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) HeadlessChrome/151.0.7922.34 Safari/537.36"
    )

    def __init__(self) -> None:
        self._conversation: list[str | None] = [None, None]

    def _headers(self) -> dict[str, str]:
        return {
            "Accept": "*/*",
            "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
            "Origin": self._BASE,
            "Referer": f"{self._BASE}/",
            "User-Agent": self._USER_AGENT,
            "x-same-domain": "1",
            "x-goog-ext-525001261-jspb": json.dumps(
                [1, None, None, None, "cf41b0e0dd7d53e5", None, None, 0,
                 [4, 6, 4, 6], None, None, 1, None, None, 6, None, str(uuid.uuid4())]
            ).replace(" ", ""),
            "x-goog-ext-525005358-jspb": json.dumps([str(uuid.uuid4()), 1]).replace(" ", ""),
            "x-goog-ext-73010989-jspb": "[0]",
            "x-goog-ext-73010990-jspb": "[0,0,0]",
            "Accept-Language": "en-US",
        }

    def _extract(self, body: str) -> Completion:
        if body.startswith(")]}'"):
            body = body[4:]
        parts: list[str] = []
        for line in body.split("\n"):
            line = line.strip()
            if not line.startswith("[["):
                continue
            try:
                data = json.loads(line)
            except (json.JSONDecodeError, TypeError):
                continue
            for item in data:
                if not (isinstance(item, list) and len(item) >= 3 and item[0] == "wrb.fr" and item[2]):
                    continue
                try:
                    inner = json.loads(item[2])
                except (json.JSONDecodeError, TypeError):
                    continue
                if (isinstance(inner, list) and len(inner) > 1
                        and isinstance(inner[1], list) and len(inner[1]) >= 2):
                    self._conversation = [inner[1][0], inner[1][1]]
                if isinstance(inner, list) and len(inner) > 4 and inner[4]:
                    for segment in inner[4]:
                        if not (isinstance(segment, list) and len(segment) > 1):
                            continue
                        text = segment[1]
                        if isinstance(text, list) and len(text) > 0:
                            text = text[0]
                        if isinstance(text, str):
                            parts.append(text)
        content = _clean_repeated("".join(parts))
        if not content:
            raise ProviderError("gemini returned an empty completion")
        return Completion(content, self.default_model, self.name)

    async def complete(self, request: ChatRequest, model: str | None = None) -> Completion:
        # Stateless: each request starts a fresh anonymous conversation.
        self._conversation = [None, None]
        message = _last_user_message(request)
        query = (
            f"?bl=boq_assistant-bard-web-server_20260904.05_p0"
            f"&f.sid=-{int(time.time() * 1000) % 100000000}"
            f"&hl=en-US&_reqid={int(time.time() * 10000) % 10000000}&rt=c"
        )
        inner_request = [[message, 0, None, None, None, None, 0], ["en-US"], self._conversation]
        body = {"f.req": json.dumps([None, json.dumps(inner_request)])}
        last_error: Exception | None = None
        for attempt in range(2):
            try:
                async with httpx.AsyncClient(headers=self._headers(), timeout=90, follow_redirects=True) as client:
                    await client.get(self._BASE, timeout=30)
                    response = await client.post(self._BASE + self._ENDPOINT + query, data=body)
                response.raise_for_status()
                completion = self._extract(response.text)
                if completion.content:
                    return completion
                last_error = ProviderError("gemini returned an empty completion")
            except (httpx.HTTPError, ValueError) as error:
                last_error = error
            await asyncio.sleep(0.5 * (attempt + 1))
        raise ProviderError(f"gemini failed: {last_error}") from last_error


def configured_providers() -> list[Provider]:
    """Gemini's anonymous web endpoint (code: a reverse-engineered handshake) plus
    every usable entry in registry/providers.json (data: declarative adapters).
    Env-key entries join only when their variable is set."""
    from .registry import registry_providers

    return [GeminiProvider(), *registry_providers()]


def sorted_providers(providers: list[Provider]) -> list[Provider]:
    """Order a list of providers from smartest to weakest fallback."""
    return sorted(providers, key=lambda p: p.smartness, reverse=True)


@dataclass(frozen=True)
class ProbeResult:
    name: str
    alive: bool
    latency_ms: float
    model: str
    error: str


async def probe_providers(providers: list[Provider]) -> list[ProbeResult]:
    """Probe all providers concurrently and return results sorted by smartness descending."""
    async def _probe_one(provider: Provider) -> ProbeResult:
        alive, latency_ms, model, error = await provider.probe()
        return ProbeResult(provider.name, alive, latency_ms, model, error)
    results = await asyncio.gather(*[_probe_one(p) for p in providers])
    return sorted(results, key=lambda r: next(p.smartness for p in providers if p.name == r.name), reverse=True)
