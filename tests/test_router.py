import pytest

from free_llm_router.models import ChatRequest
from free_llm_router.providers import (
    Completion,
    Provider,
    ProviderError,
    _clean_repeated,
    configured_providers,
    sorted_providers,
)
from free_llm_router.registry import load_registry


def registry_entry(name):
    return next(e for e in load_registry()["providers"] if e["name"] == name)
from free_llm_router.router import LLMRouter


class ProbeWorkingProvider(Provider):
    name = "probe-working"
    default_model = "probe-model"
    smartness = 60

    async def complete(self, request, model=None):
        return Completion("4", model or self.default_model, self.name)


class ProbeFailingProvider(Provider):
    name = "probe-failing"
    default_model = "probe-model"
    smartness = 60

    async def complete(self, request, model=None):
        raise ProviderError("down")


class FailingProvider(Provider):
    name = "fail"
    default_model = "fail-model"
    smartness = 100

    async def complete(self, request, model=None):
        raise ProviderError("unavailable")


class WorkingProvider(Provider):
    name = "working"
    default_model = "working-model"
    smartness = 10

    async def complete(self, request, model=None):
        return Completion("ok", model or self.default_model, self.name)


class SmarterProvider(Provider):
    name = "smarter"
    default_model = "smarter-model"
    smartness = 50

    async def complete(self, request, model=None):
        return Completion("smart", self.default_model, self.name)


@pytest.mark.asyncio
async def test_router_falls_back_to_next_provider():
    router = LLMRouter([FailingProvider(), WorkingProvider()])
    result = await router.complete(ChatRequest(messages=[{"role": "user", "content": "hi"}]))
    assert result.content == "ok"
    assert result.provider == "working"


@pytest.mark.asyncio
async def test_prefixed_model_selects_provider_and_model():
    router = LLMRouter([WorkingProvider()])
    result = await router.complete(ChatRequest(model="working:custom", messages=[{"role": "user", "content": "hi"}]))
    assert result.model == "custom"


@pytest.mark.asyncio
async def test_router_tries_smartest_provider_first():
    router = LLMRouter([WorkingProvider(), SmarterProvider()])
    result = await router.complete(ChatRequest(messages=[{"role": "user", "content": "hi"}]))
    assert result.provider == "smarter"


def test_providers_sorted_by_smartness_descending():
    ordered = sorted_providers([WorkingProvider(), SmarterProvider(), FailingProvider()])
    assert [p.name for p in ordered] == ["fail", "smarter", "working"]


def test_clean_repeated_dedupes_streamed_copies():
    assert _clean_repeated("ParisParisParis") == "Paris"
    assert _clean_repeated("hello worldhello world") in ("hello world", "hello worldhello world")


def test_configured_providers_include_anonymous_backbone():
    # The registry is rewritten daily by discovery: derive expectations from it.
    from free_llm_router.registry import USABLE

    entries = load_registry()["providers"]
    usable = [e for e in entries if e.get("status", "active") in USABLE]
    anonymous = {e["name"] for e in usable
                 if not (isinstance(e.get("auth"), dict) and "env" in e["auth"])}
    disabled = {e["name"] for e in entries if e.get("status", "active") not in USABLE}
    names = {provider.name for provider in configured_providers()}
    assert anonymous, "registry has no usable anonymous provider"
    assert names >= {"gemini"} | anonymous
    assert not names & disabled


def test_zen_uses_public_bearer_and_opencode_agent():
    entry = registry_entry("zen")
    assert entry["auth"] == {"bearer": "public"} and entry["headers"]["User-Agent"].startswith("opencode/")
    assert entry["models"][0] == "big-pickle"


@pytest.mark.parametrize("name", ["kilo", "ovh", "llm7"])
def test_anonymous_entries_need_no_key(name):
    entry = registry_entry(name)
    assert entry["auth"] == "none" and entry["adapter"] == "openai-chat" and entry["models"]


@pytest.mark.asyncio
async def test_probe_returns_alive_for_working_provider():
    alive, latency, model, error = await ProbeWorkingProvider().probe()
    assert alive is True
    assert latency >= 0
    assert model == "probe-model"
    assert error == ""


@pytest.mark.asyncio
async def test_probe_returns_dead_for_failing_provider():
    alive, latency, model, error = await ProbeFailingProvider().probe()
    assert alive is False
    assert model == ""
    assert "down" in error


def test_probe_result_dataclass():
    from free_llm_router.providers import ProbeResult
    result = ProbeResult("x", False, 1.5, "", "boom")
    assert result.name == "x"
    assert result.alive is False
    assert result.latency_ms == 1.5
    assert result.model == ""
    assert result.error == "boom"


def test_clean_repeated_long_bodies_are_fast_and_correct():
    import time

    answer = "".join(f"Paragraph {i}: generators yield values lazily, one at a time. " for i in range(120))
    for body in (answer * 3, answer[:3000] + answer[:6000] + answer):  # exact copies, cumulative snapshots
        start = time.monotonic()
        assert _clean_repeated(body) == answer.strip()
        assert time.monotonic() - start < 1  # the quadratic version took minutes here
