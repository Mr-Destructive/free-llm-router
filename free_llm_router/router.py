from __future__ import annotations

import time

from .models import ChatRequest
from .providers import Completion, Provider, ProviderError, sorted_providers


class NoProviderAvailable(RuntimeError):
    pass


class LLMRouter:
    def __init__(self, providers: list[Provider], cooldown_seconds: float = 60) -> None:
        # Smartest providers first; weaker ones are fallbacks.
        self.providers = sorted_providers(providers)
        self.cooldown_seconds = cooldown_seconds
        self._cooling_until: dict[str, float] = {}

    def _cooling(self, provider: Provider) -> bool:
        return getattr(provider, "shared", True) and self._cooling_until.get(provider.name, 0) > time.monotonic()

    async def complete(self, request: ChatRequest) -> Completion:
        wanted_provider, separator, wanted_model = request.model.partition(":")
        if separator:
            # "provider:model" (the model may itself contain colons, e.g. "kilo:x/y:free")
            candidates = [provider for provider in self.providers if provider.name == wanted_provider]
        else:
            # A bare provider name pins it; anything else ("auto", "gpt-4") uses everyone.
            candidates = [p for p in self.providers if p.name == request.model] or self.providers
        # A provider that just returned 429 waits a minute, unless nothing else is left.
        ready = [p for p in candidates if not self._cooling(p)] or candidates
        errors = []
        for provider in ready:
            try:
                return await provider.complete(request, (wanted_model or None) if separator else None)
            except ProviderError as error:
                errors.append(str(error))
                if error.rate_limited and getattr(provider, "shared", True):
                    self._cooling_until[provider.name] = time.monotonic() + self.cooldown_seconds
        detail = "; ".join(errors) or "no configured provider matches the requested model"
        raise NoProviderAvailable(detail)
