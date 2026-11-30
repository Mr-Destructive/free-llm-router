# Provider Status Report

_Generated: 2026-11-30 18:00:47 UTC_

## Resident Providers

| Provider | Alive | HTTP | Latency | Model | Error |
|----------|-------|------|---------|-------|-------|
| gemini | ✅ | 200 | 12041ms | gemini-2.5-flash |  |
| kilo | ❌ | 404 | 1080ms |  | {"error":"The requested model 'minimax/minimax-m3:free' does not exist. Please u |
| zen | ❌ | 429 | 79ms |  | {"type":"error","error":{"type":"FreeUsageLimitError","message":"Free usage limi |
| ovh | ✅ | 200 | 871ms | gpt-oss-20b |  |
| llm7 | ❌ | 400 | 596ms |  | {"error":{"message":"Model 'minimax-m2.7' is currently unavailable.","type":"inv |

> **⚠ 3 resident provider(s) are dead:** kilo, zen, llm7


## Candidate Endpoints

| Provider | Alive | HTTP | Latency | Model | Note |
|----------|-------|------|---------|-------|------|
| aihorde | ❌ | 200 | 420ms |  | alive for images only |
| ollama-cloud | ❌ | 401 | 121ms |  | requires API key |
| pollinations | ❌ | 200 | 589ms |  |  |
| perplexity | ❌ | 403 | 48ms |  | Cloudflare-gated |

## Summary

- Resident alive: **2/5**
- Candidates tested: **4**
- New anonymous providers found: **0**
