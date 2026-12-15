# Provider Status Report

_Generated: 2026-12-15 00:09:29 UTC_

## Resident Providers

| Provider | Alive | HTTP | Latency | Model | Error |
|----------|-------|------|---------|-------|-------|
| gemini | ✅ | 200 | 8612ms | gemini-2.5-flash |  |
| kilo | ❌ | 404 | 815ms |  | {"error":"The requested model 'minimax/minimax-m3:free' does not exist. Please u |
| zen | ❌ | 429 | 153ms |  | {"type":"error","error":{"type":"FreeUsageLimitError","message":"Free usage limi |
| ovh | ✅ | 200 | 1158ms | gpt-oss-20b |  |
| llm7 | ✅ | 200 | 2268ms | minimax-m2.7 |  |

> **⚠ 2 resident provider(s) are dead:** kilo, zen


## Candidate Endpoints

| Provider | Alive | HTTP | Latency | Model | Note |
|----------|-------|------|---------|-------|------|
| aihorde | ❌ | 200 | 246ms |  | alive for images only |
| ollama-cloud | ❌ | 401 | 154ms |  | requires API key |
| pollinations | ❌ | 400 | 2326ms |  |  |
| perplexity | ❌ | 403 | 68ms |  | Cloudflare-gated |

## Summary

- Resident alive: **3/5**
- Candidates tested: **4**
- New anonymous providers found: **0**
