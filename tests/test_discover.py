import copy
import importlib.util
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("discover", Path(__file__).resolve().parent.parent / "scripts" / "discover.py")
discover = importlib.util.module_from_spec(spec)
sys.modules["discover"] = discover
spec.loader.exec_module(discover)

EntryResult, ScanResult, merge = discover.EntryResult, discover.ScanResult, discover.merge
ENTRY = {"name": "kilo", "base_url": "https://api.kilo.ai/api/gateway/v1", "adapter": "openai-chat",
         "models": ["a", "b", "c"], "smartness": 75, "auth": "none", "status": "active", "source": "seed"}


def reg(*entries):
    return {"providers": [copy.deepcopy(e) for e in entries]}


def test_rate_limits_alone_never_drop_models_or_count_as_failures():
    r, state = reg(ENTRY), {}
    for _ in range(discover.BUSY_DISABLE_AFTER - 1):
        merge(r, state, [EntryResult("kilo", busy=True)], [])
    assert r["providers"][0]["models"] == ["a", "b", "c"] and r["providers"][0]["status"] == "busy"
    assert "kilo" not in state["fail_streak"]


def test_permanently_busy_provider_is_disabled_then_revived():
    r, state = reg(ENTRY), {}
    for _ in range(discover.BUSY_DISABLE_AFTER):
        merge(r, state, [EntryResult("kilo", busy=True)], [])
    assert r["providers"][0]["status"] == "disabled"
    assert r["providers"][0]["models"] == ["a", "b", "c"]  # kept for revival
    merge(r, state, [EntryResult("kilo", ok_models=["a"])], [])
    assert r["providers"][0]["status"] == "active" and "kilo" not in state["busy_streak"]


def test_busy_streak_resets_when_provider_answers():
    r, state = reg(ENTRY), {}
    for _ in range(discover.BUSY_DISABLE_AFTER - 1):
        merge(r, state, [EntryResult("kilo", busy=True)], [])
    merge(r, state, [EntryResult("kilo", ok_models=["a"])], [])
    for _ in range(discover.BUSY_DISABLE_AFTER - 1):
        merge(r, state, [EntryResult("kilo", busy=True)], [])
    assert r["providers"][0]["status"] == "busy"


def test_dead_models_pruned_while_provider_is_busy():
    r, state = reg(ENTRY), {}
    for _ in range(discover.DROP_MODEL_AFTER):
        merge(r, state, [EntryResult("kilo", busy=True, hard_failed=["a", "c"])], [])
    assert r["providers"][0]["models"] == ["b"]


def test_last_model_never_dropped():
    r, state = reg(ENTRY), {}
    for _ in range(discover.DROP_MODEL_AFTER + 2):
        merge(r, state, [EntryResult("kilo", busy=True, hard_failed=["a", "b", "c"])], [])
    assert r["providers"][0]["models"] == ["a", "b", "c"]


def test_disable_after_streak_then_revive():
    r, state = reg(ENTRY), {}
    for _ in range(discover.DISABLE_AFTER):
        merge(r, state, [EntryResult("kilo", hard_failed=["a"])], [])
    assert r["providers"][0]["status"] == "disabled"
    merge(r, state, [EntryResult("kilo", ok_models=["b"])], [])
    assert r["providers"][0]["status"] == "active"


def test_model_dropped_after_repeated_hard_failures():
    r, state = reg(ENTRY), {}
    for _ in range(discover.DROP_MODEL_AFTER):
        merge(r, state, [EntryResult("kilo", ok_models=["b"], hard_failed=["a"])], [])
    assert r["providers"][0]["models"] == ["b", "c"]


def test_new_endpoint_added_with_adapter_and_valid():
    r, state = reg(ENTRY), {}
    scan = ScanResult("newlab", "https://api.newlab.ai/v1", "NEWLAB_API_KEY", used_key=True,
                      adapter="anthropic-messages", ok_models=["claude-x"])
    merge(r, state, [], [scan])
    new = r["providers"][-1]
    assert new["name"] == "newlab" and new["adapter"] == "anthropic-messages" and new["auth"] == {"env": "NEWLAB_API_KEY"}
    from free_llm_router.registry import validate_registry
    assert validate_registry(r) == []


def test_catalog_expansion_maps_sdk_to_adapter():
    candidates = [{"name": "kilo", "base_url": ENTRY["base_url"]}]
    catalog = [{"name": "kilo", "base_url": "https://new.kilo.ai/v1", "auth_env": None, "adapter": "openai-chat", "doc": None},
               {"name": "lab", "base_url": "https://api.lab.ai/v1", "auth_env": "LAB_KEY", "adapter": "anthropic-messages",
                "doc": "https://docs.lab.ai"}]
    discover.expand_candidates(candidates, catalog)
    assert candidates[0]["alt_base_url"] == "https://new.kilo.ai/v1"
    assert candidates[1] == {"name": "lab", "base_url": "https://api.lab.ai/v1", "source": "models.dev",
                             "auth_env": "LAB_KEY", "adapter": "anthropic-messages", "doc": "https://docs.lab.ai"}


def test_rank_models_prefers_free_and_skips_non_chat():
    ids = ["text-embedding-3", "big-405b", "small-8b:free", "whisper-1", "jev-1.14"]
    assert discover.rank_models(ids, prefer_free=True)[0] == "small-8b:free"
    assert discover.rank_models(ids) == ["big-405b", "small-8b:free"]


def test_promote_drafts(tmp_path, monkeypatch):
    import json
    registry = tmp_path / "providers.json"
    drafts = tmp_path / "drafts.json"
    registry.write_text(json.dumps(reg(ENTRY)))
    draft = {"name": "kilo", "base_url": "https://api.odd.ai", "adapter": "template", "models": ["m"],
             "template": {"method": "POST", "path": "/gen", "body": {"q": "{{prompt}}"}, "response": {"content_path": "out"}},
             "status": "candidate", "source": "drafted", "auth": "none", "smartness": 30}
    drafts.write_text(json.dumps([draft]))
    monkeypatch.setattr(discover, "REGISTRY", registry)
    monkeypatch.setattr(discover, "DRAFTS", drafts)
    assert discover.promote_drafts() == 0
    promoted = json.loads(registry.read_text())["providers"][-1]
    assert promoted["name"] == "kilo-2" and promoted["status"] == "active" and not drafts.exists()


async def test_probe_uses_fresh_numbers_and_rejects_canned_answers(monkeypatch):
    from free_llm_router.providers import Completion

    class Canned:
        async def complete_with(self, request, model):
            return Completion("42", model, "canned")

    class Real:
        async def complete_with(self, request, model):
            a, b = [int(n) for n in __import__("re").findall(r"\d+", request.messages[0].content)]
            return Completion(f"The answer is {a + b}.", model, "real")

    monkeypatch.setattr(discover.random, "randint", lambda lo, hi: 50)
    assert (await discover.probe(Canned(), "m")).ok is False   # 50 + 50 = 100, not 42
    assert (await discover.probe(Real(), "m")).ok is True


async def test_draft_gets_one_repair_turn(monkeypatch):
    from free_llm_router.providers import Completion

    good = '{"template": {"method": "POST", "path": "/gen", "body": {"q": "{{prompt}}"}, "response": {"content_path": "out"}}, "models": ["m"]}'

    class LLM:
        def __init__(self):
            self.calls = []

        async def complete(self, request):
            self.calls.append(request)
            return Completion("here you go: {broken" if len(self.calls) == 1 else good, "x", "llm")

    class Page:
        text = "<p>POST /gen with q</p>"

    class Client:
        def __init__(self, *a, **k): ...
        async def __aenter__(self): return self
        async def __aexit__(self, *a): ...
        async def get(self, url): return Page()

    async def passing_probe(provider, model):
        return discover.Probe(True)

    monkeypatch.setattr(discover.httpx, "AsyncClient", Client)
    monkeypatch.setattr(discover, "probe", passing_probe)
    llm = LLM()
    scan = ScanResult("odd", "https://api.odd.ai", None, used_key=False, doc="https://docs.odd.ai")
    entry, note = await discover.draft_entry(scan, {}, llm)
    assert entry and entry["status"] == "candidate" and entry["template"]["path"] == "/gen"
    assert len(llm.calls) == 2 and "not usable" in llm.calls[1].messages[-1].content
