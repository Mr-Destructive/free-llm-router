# Provider Status Report

_Generated: 2026-12-21 13:59:26 UTC_

## Resident Providers

| Provider | Alive | HTTP | Latency | Model | Error |
|----------|-------|------|---------|-------|-------|
| gemini | ✅ | 200 | 55750ms | gemini-2.5-flash |  |
| kilo | ❌ | 404 | 262ms |  | {"error":"The requested model 'minimax/minimax-m3:free' does not exist. Please u |
| zen | ❌ | 429 | 42ms |  | {"type":"error","error":{"type":"FreeUsageLimitError","message":"Free usage limi |
| ovh | ❌ | 429 | 464ms |  | {
  "message":"API rate limit exceeded",
  "request_id":"a7e6a4026bc289359e48037 |
| llm7 | ❌ | 400 | 177ms |  | {"error":{"message":"Model 'minimax-m2.7' is currently unavailable.","type":"inv |

> **⚠ 4 resident provider(s) are dead:** kilo, zen, ovh, llm7


## Candidate Endpoints

| Provider | Alive | HTTP | Latency | Model | Note |
|----------|-------|------|---------|-------|------|
| aihorde | ❌ | 200 | 236ms |  | alive for images only |
| ollama-cloud | ❌ | 401 | 46ms |  | requires API key |
| pollinations | ❌ | 400 | 421ms |  |  |
| perplexity | ❌ | 403 | 21ms |  | Cloudflare-gated |

## Summary

- Resident alive: **1/5**
- Candidates tested: **4**
- New anonymous providers found: **0**
