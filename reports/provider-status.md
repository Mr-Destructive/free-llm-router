# Provider Status Report

_Generated: 2026-12-07 18:15:05 UTC_

## Resident Providers

| Provider | Alive | HTTP | Latency | Model | Error |
|----------|-------|------|---------|-------|-------|
| gemini | ✅ | 200 | 455592ms | gemini-2.5-flash |  |
| kilo | ❌ | 404 | 669ms |  | {"error":"The requested model 'minimax/minimax-m3:free' does not exist. Please u |
| zen | ❌ | 429 | 159ms |  | {"type":"error","error":{"type":"FreeUsageLimitError","message":"Free usage limi |
| ovh | ✅ | 200 | 972ms | gpt-oss-20b |  |
| llm7 | ❌ | 400 | 291ms |  | {"error":{"message":"Model 'minimax-m2.7' is currently unavailable.","type":"inv |

> **⚠ 3 resident provider(s) are dead:** kilo, zen, llm7


## Candidate Endpoints

| Provider | Alive | HTTP | Latency | Model | Note |
|----------|-------|------|---------|-------|------|
| aihorde | ❌ | 200 | 421ms |  | alive for images only |
| ollama-cloud | ❌ | 401 | 187ms |  | requires API key |
| pollinations | ❌ | 200 | 529ms |  |  |
| perplexity | ❌ | 403 | 31ms |  | Cloudflare-gated |

## Summary

- Resident alive: **2/5**
- Candidates tested: **4**
- New anonymous providers found: **0**
