# free-llm-router

An OpenAI-compatible gateway that routes chat requests to free cloud LLMs without
charging you or requiring a paid API subscription. It accepts OpenAI-compatible
chat requests and answers from whatever free provider is available, smartest
model first.

## Quick start

```bash
python -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/free-llm-router
```

The server listens on `http://127.0.0.1:8787`. Providers come from
**`registry/providers.json`**, a data file the daily discovery workflow keeps
current, plus Gemini's anonymous web endpoint. Today the ones that need **no
login and no API key** are Gemini, Kilo (OpenRouter-style `:free` models),
Zen (opencode's free tier), OVH AI Endpoints, LLM7 and Pollinations, each
failing over across its own free models.

```bash
curl http://127.0.0.1:8787/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"auto", "messages":[{"role":"user","content":"Explain Python generators."}]}'
```

Use it with the OpenAI SDK:

```python
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8787/v1", api_key="not-used")
reply = client.chat.completions.create(
    model="auto", messages=[{"role": "user", "content": "Hello"}]
)
print(reply.choices[0].message.content)
```

## Providers: a registry of declarative adapters

Every provider except Gemini web is one JSON entry in `registry/providers.json`:

```json
{
  "name": "zen",
  "base_url": "https://opencode.ai/zen/v1",
  "adapter": "openai-chat",
  "models": ["big-pickle", "mimo-v2.5-free", "nemotron-3.5-lightning-free"],
  "smartness": 70,
  "auth": {"bearer": "public"},
  "headers": {"User-Agent": "opencode/1.2.31"},
  "status": "active"
}
```

- **`adapter`** says how to talk to the API. It is either a preset —
  `openai-chat`, `anthropic-messages`, `gemini`, `ollama-chat`, `cohere-v2`,
  `text-get` — or `"template"` with a full template. Presets are templates too,
  and an entry can override parts of one.
- **`auth`**: `"none"`, `{"bearer": "literal"}` or `{"env": "VAR"}`. An env entry
  is used only where that variable is set. `${VAR}` in `base_url` is filled
  from the environment (Cloudflare's account id).
- **`status`**: `active` and `busy` are used; `disabled` and `candidate` are not.
  `"pin_models": true` stops discovery from rewriting an entry's models.
- `python -m free_llm_router.registry --validate` checks the file. At runtime a
  bad entry is skipped, never fatal.

### Templates: new APIs without new code

An API that fits no preset is described, not coded:

```json
{
  "adapter": "template",
  "template": {
    "method": "POST",
    "path": "/generate",
    "auth_header": {"name": "x-key", "format": "{key}"},
    "body": {"model": "{{model}}", "input": "{{prompt}}", "limit": "{{max_tokens|512}}"},
    "response": {"content_path": ["output.text"], "model_path": "model"}
  }
}
```

Placeholders: `{{messages}}`, `{{chat_messages}}` (no system), `{{system}}`,
`{{gemini_contents}}`, `{{gemini_system}}`, `{{prompt}}`, `{{prompt_url}}`,
`{{model}}`, `{{temperature}}`, `{{max_tokens}}`. A string that is exactly one
placeholder becomes the value itself (lists stay lists); a missing value is
dropped from the body; `|default` fills in.

One engine (`free_llm_router/adapters.py`) interprets every spec, so no
generated code ever runs.

Safety rules, enforced on every spec:
- the path must be relative to the entry's https `base_url`
- only the known placeholders are allowed
- credentials go only through `auth`/`auth_header`
- redirects are not followed
- responses are capped at 4 MiB

## Model routing

- `model: "auto"` (or any unknown name): every enabled provider, smartest first.
- `model: "<provider>"` or `"<provider>:<model>"`: pin one, e.g.
  `kilo:poolside/laguna-s-2.1:free`.
- A shared provider that returns 429 is skipped for 60 seconds.
- `GET /v1/models` and `GET /healthz` show what is enabled; `stream: true`
  returns OpenAI Server-Sent Events.

## How the Gemini adapter works

The `gemini.google.com` web app calls an undocumented streaming RPC:

```
POST /_/BardChatUi/data/assistant.lamda.BardFrontendService/StreamGenerate
```

That endpoint works for logged-out visitors when the browser handshake is
repeated exactly: the `bl` build id, a fresh `f.sid` and `_reqid` in the query
string, browser `User-Agent`, and the `x-goog-ext-*` JSPB headers carrying newly
generated UUIDs. No authentication is ever sent. The `Freq` form body carries the
prompt; responses come back as Google's `)]}'`-prefixed framed JSON, which the
adapter parses, dedupes Gemini's repeated streamed segments, and cleans the
code-runner annotation blocks.

This is a private, undocumented endpoint: Google can change or restrict it
without notice, and it is used for personal automation. If Gemini is throttled
or blocked, the API-key providers kick in automatically.

## Limits

- Gemini's anonymous path is undocumented. The build id (`boq_...`) and response
  framing can change; the adapter pins the current one and retries transient
  failures twice.
- opencode's Zen free tier is per-model rate-limited and some models are
  occasionally busy; the router fails over between the free models automatically.
- Kilo's `:free` models, OVH's anonymous pool, and LLM7's turbo tier are all
  shared: expect 429s and transient 503s under load. Each provider exhausts its
  own model list before giving up, and the router then moves to the next
  provider.
- ChatGPT and Meta AI have no anonymous no-login endpoint — both gate anonymous
  visitors behind login/anti-bot challenges — so they are **not** adapter
  candidates here and are intentionally not included.
- "Free" means no paid subscription. Groq/OpenRouter/Mistral/Cloudflare still
  expect a free API-key signup; Gemini, Kilo, Zen, OVH and LLM7 alone need
  nothing.

## Discovery: the registry maintains itself

`scripts/discover.py`, run daily by `.github/workflows/discover.yml`, does
three things:

1. **Re-verifies every registry entry.** A model counts only if it answers
   "What is 17 + 25?" with 42.
2. **Grows its own candidate list** from the [models.dev](https://models.dev)
   catalog: about 300 providers with base URLs, key env names and SDK types.
   It also keeps the seeds in `registry/candidates.json`, which covers
   OpenRouter, Groq, Cerebras, Together, DeepInfra, NVIDIA, DeepSeek, Moonshot,
   DashScope, Zhipu, SiliconFlow, MiniMax, Anthropic, Google, Cohere, Ollama,
   Pollinations and more.
3. **Detects the adapter for each candidate.** It uses the candidate's hint,
   then the catalog's SDK type, then probes the presets in order. It then lists
   models, ranks them (free ones first without a key) and verifies the best.

**Self-healing rules:**

| Event | Effect |
|---|---|
| Passes | `active` |
| 429 | `busy`: still used, never counted as a failure |
| 5 failing runs in a row | `disabled` (never deleted; a later pass revives it) |
| A model fails hard 3 runs in a row | dropped from the entry |
| Working endpoint not in the registry | added, with its detected adapter |
| Provider moved to the URL the catalog now lists | moved, registry entries included |

**Drafting adapters for unknown APIs** (`--draft-unknown`, on in the
workflow):
- **When:** a host answers but fits no preset.
- **Draft:** discovery fetches the provider's documentation page and asks the
  router's own LLMs to write a template spec.
- **Checks:** the spec is validated and live-tested.
- **Review:** the workflow opens a **pull request** with it.
- **Why a PR:** documentation pages are untrusted input, so a drafted spec
  never activates on its own.

The workflow commits only real changes (registry, candidates, failure
streaks); a healthy day makes no commit.

**Secrets:** these are optional and listed explicitly in the workflow. Each
key is sent only to its own provider's base URL. To scan a provider the report
lists under "Need a key", add its secret to the repo and a line under the
Discover step.

```bash
python scripts/discover.py --dry-run          # report only
python scripts/discover.py --only kilo,zen    # a few names
python scripts/discover.py --draft-unknown    # also draft templates
```
