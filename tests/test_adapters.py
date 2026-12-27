import json

import pytest

from free_llm_router.adapters import (
    PRESETS,
    TemplateProvider,
    build_context,
    expand_base_url,
    get_path,
    render,
    resolve_template,
    validate_template,
)
from free_llm_router.models import ChatRequest
from free_llm_router.providers import ProviderError
from free_llm_router.registry import registry_providers, validate_entry, validate_registry, registry_path

REQ = ChatRequest(messages=[{"role": "system", "content": "be brief"}, {"role": "user", "content": "hi there"}],
                  max_tokens=50)
ENTRY = {"name": "example", "base_url": "https://api.example.com/v1", "adapter": "openai-chat",
         "models": ["m1", "m2"], "smartness": 30, "auth": "none", "status": "active"}


class FakeResponse:
    def __init__(self, status=200, payload=None, text=None):
        self.status_code = status
        self._payload = payload
        self.text = text if text is not None else json.dumps(payload)
        self.content = self.text.encode()

    def json(self):
        if self._payload is None:
            raise ValueError("not json")
        return self._payload


def capture(monkeypatch, responses):
    """Patch httpx so each request gets the next scripted response; record requests."""
    sent = []

    class Client:
        def __init__(self, *a, **k): ...
        async def __aenter__(self): return self
        async def __aexit__(self, *a): ...
        async def request(self, method, url, params=None, json=None, headers=None):
            sent.append({"method": method, "url": url, "params": params, "json": json, "headers": headers})
            return responses.pop(0)
    monkeypatch.setattr("free_llm_router.adapters.httpx.AsyncClient", Client)
    return sent


# --- templates ------------------------------------------------------------------

def test_every_preset_is_valid():
    for name, template in PRESETS.items():
        assert validate_template(template) == [], name


def test_shipped_registry_is_valid():
    assert validate_registry(json.loads(registry_path().read_text())) == []


@pytest.mark.parametrize("bad", [
    {"path": "https://evil.example.com/x", "response": {"type": "text"}},
    {"path": "/../x", "response": {"type": "text"}},
    {"path": "/x", "body": {"a": "{{api_key}}"}, "response": {"type": "text"}},
    {"path": "/x", "headers": {"Authorization": "Bearer x"}, "response": {"type": "text"}},
    {"path": "/x", "auth_header": {"name": "x-key", "format": "no-key-here"}, "response": {"type": "text"}},
    {"path": "/x", "response": {"type": "json"}},
])
def test_unsafe_or_broken_templates_rejected(bad):
    assert validate_template(bad)


def test_render_inserts_structures_drops_missing_and_applies_defaults():
    ctx = build_context(REQ, "m1")
    body = render(PRESETS["anthropic-messages"]["body"], ctx)
    assert body == {"model": "m1", "system": "be brief", "messages": [{"role": "user", "content": "hi there"}],
                    "max_tokens": 50}
    no_limit = render({"max_tokens": "{{max_tokens|1024}}", "t": "{{temperature}}"},
                      build_context(ChatRequest(messages=[{"role": "user", "content": "x"}]), "m"))
    assert no_limit == {"max_tokens": 1024}


def test_gemini_shapes_and_url_encoding():
    ctx = build_context(REQ, "gemini-3-flash")
    body = render(PRESETS["gemini"]["body"], ctx)
    assert body["contents"] == [{"role": "user", "parts": [{"text": "hi there"}]}]
    assert body["systemInstruction"] == {"parts": [{"text": "be brief"}]}
    assert render("/{{prompt_url}}", ctx, url=True) == "/hi%20there"


def test_get_path():
    data = {"choices": [{"message": {"content": "ok"}}], "data": [{"id": "a"}, {"id": "b"}]}
    assert get_path(data, "choices.0.message.content") == "ok"
    assert get_path(data, "data.*.id") == ["a", "b"]
    assert get_path(data, "choices.3.x") is None


def test_env_in_base_url():
    assert expand_base_url("https://x.com/a/${ACC}/v1", {"ACC": "42"}) == "https://x.com/a/42/v1"
    assert expand_base_url("https://x.com/a/${ACC}/v1", {}) is None


# --- provider ---------------------------------------------------------------------

async def test_openai_call_and_reasoning_fallback(monkeypatch):
    sent = capture(monkeypatch, [FakeResponse(payload={"model": "m1", "choices": [{"message": {"content": None, "reasoning": "42"}}]})])
    provider = TemplateProvider("p", "https://api.example.com/v1", resolve_template(ENTRY), ["m1"], api_key="k")
    completion = await provider.complete(REQ)
    assert completion.content == "42" and completion.provider == "p"
    assert sent[0]["url"] == "https://api.example.com/v1/chat/completions"
    assert sent[0]["headers"]["Authorization"] == "Bearer k"


async def test_anthropic_auth_header(monkeypatch):
    sent = capture(monkeypatch, [FakeResponse(payload={"content": [{"text": "hello"}], "model": "c"})])
    template = resolve_template({"adapter": "anthropic-messages"})
    completion = await TemplateProvider("a", "https://api.anthropic.com/v1", template, ["c"], api_key="sk-ant").complete(REQ)
    assert completion.content == "hello"
    assert sent[0]["headers"]["x-api-key"] == "sk-ant" and "Authorization" not in sent[0]["headers"]
    assert sent[0]["headers"]["anthropic-version"]


async def test_text_get_adapter(monkeypatch):
    sent = capture(monkeypatch, [FakeResponse(text="  42 \n")])
    template = resolve_template({"adapter": "text-get"})
    completion = await TemplateProvider("t", "https://text.example.com", template, ["openai"]).complete(REQ)
    assert completion.content == "42" and sent[0]["method"] == "GET"
    assert sent[0]["url"] == "https://text.example.com/hi%20there" and sent[0]["params"] == {"model": "openai"}


async def test_failover_across_models_and_rate_limit_flag(monkeypatch):
    capture(monkeypatch, [FakeResponse(429, text="slow down"), FakeResponse(payload={"choices": [{"message": {"content": "ok"}}]})])
    provider = TemplateProvider("p", "https://api.example.com/v1", resolve_template(ENTRY), ["m1", "m2"])
    assert (await provider.complete(REQ)).model == "m2"
    capture(monkeypatch, [FakeResponse(429, text="x"), FakeResponse(429, text="x")])
    with pytest.raises(ProviderError) as info:
        await provider.complete(REQ)
    assert info.value.rate_limited


# --- registry -----------------------------------------------------------------------

def test_registry_skips_bad_inactive_and_keyless_entries():
    data = {"providers": [
        ENTRY,
        {**ENTRY, "name": "bad", "adapter": "soap"},
        {**ENTRY, "name": "off", "status": "disabled"},
        {**ENTRY, "name": "needs-key", "auth": {"env": "K1"}},
        {**ENTRY, "name": "has-key", "auth": {"env": "K2"}},
        {**ENTRY, "name": "cf", "base_url": "https://x.com/${ACC}/v1"},
    ]}
    names = [p.name for p in registry_providers(data, env={"K2": "secret"})]
    assert names == ["example", "has-key"]


def test_entry_validation():
    assert validate_entry(ENTRY) == []
    assert validate_entry({**ENTRY, "name": "gemini"})
    assert validate_entry({**ENTRY, "adapter": "template"})  # template adapter needs a template
    assert validate_entry({**ENTRY, "headers": {"x-api-key": "k"}})
    assert validate_entry({**ENTRY, "smartness": 100})
