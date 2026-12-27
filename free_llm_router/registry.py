"""The provider registry: endpoints as data (registry/providers.json).

Every entry names a base URL, an adapter (a preset API style or a full
template, see adapters.py), its models and how it authenticates. The daily
discovery workflow keeps it current; people can edit it by hand. Loading never
breaks the router: an invalid entry is skipped, an unreadable file means an
empty registry.

    python -m free_llm_router.registry --validate [path]
"""
from __future__ import annotations

import json
import logging
import os
import re
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from .adapters import PRESETS, TemplateProvider, expand_base_url, resolve_template, validate_template
from .providers import Provider

log = logging.getLogger(__name__)

REPO_REGISTRY = Path(__file__).resolve().parent.parent / "registry" / "providers.json"
PACKAGED_REGISTRY = Path(__file__).resolve().parent / "_registry" / "providers.json"
STATUSES = ("active", "busy", "disabled", "candidate")
USABLE = ("active", "busy")
_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")
_RESERVED = {"auto", "gemini"}


def registry_path() -> Path:
    override = os.getenv("FLR_REGISTRY")
    if override:
        return Path(override)
    return REPO_REGISTRY if REPO_REGISTRY.exists() else PACKAGED_REGISTRY


def validate_entry(entry: Any) -> list[str]:
    if not isinstance(entry, dict):
        return ["entry is not an object"]
    errors: list[str] = []
    name = entry.get("name")
    if not isinstance(name, str) or not _NAME.match(name):
        errors.append(f"name {name!r} must be lowercase letters, digits and dashes")
    elif name in _RESERVED:
        errors.append(f"name {name!r} is reserved")
    base_url = entry.get("base_url")
    if not isinstance(base_url, str) or urlsplit(base_url).scheme != "https" or not urlsplit(base_url).netloc:
        errors.append(f"{name}: base_url must be an https URL")
    adapter = entry.get("adapter", "openai-chat")
    if adapter != "template" and adapter not in PRESETS:
        errors.append(f"{name}: adapter must be one of {', '.join([*PRESETS, 'template'])}")
    if adapter == "template" and not entry.get("template"):
        errors.append(f'{name}: adapter "template" needs a template')
    errors += [f"{name}: {e}" for e in validate_template(resolve_template(entry))]
    models = entry.get("models")
    if not isinstance(models, list) or not models or not all(isinstance(m, str) and m for m in models):
        errors.append(f"{name}: models must be a non-empty list of strings")
    smartness = entry.get("smartness", 30)
    if not isinstance(smartness, int) or not 0 <= smartness <= 99:
        errors.append(f"{name}: smartness must be an integer 0-99 (100 is Gemini web)")
    if entry.get("status", "active") not in STATUSES:
        errors.append(f"{name}: status must be one of {', '.join(STATUSES)}")
    auth = entry.get("auth", "none")
    if not (auth == "none" or (isinstance(auth, dict) and len(auth) == 1 and (
            isinstance(auth.get("env"), str) or isinstance(auth.get("bearer"), str)))):
        errors.append(f'{name}: auth must be "none", {{"env": "VAR"}} or {{"bearer": "literal"}}')
    headers = entry.get("headers", {})
    if not isinstance(headers, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in headers.items()):
        errors.append(f"{name}: headers must map strings to strings")
    elif any(k.lower() in ("authorization", "x-api-key", "x-goog-api-key", "cookie") for k in headers):
        errors.append(f"{name}: put credentials in auth, not headers")
    return errors


def validate_registry(data: Any) -> list[str]:
    if not isinstance(data, dict) or not isinstance(data.get("providers"), list):
        return ['registry must be an object with a "providers" list']
    errors: list[str] = []
    seen: set[str] = set()
    for entry in data["providers"]:
        errors += validate_entry(entry)
        name = entry.get("name") if isinstance(entry, dict) else None
        if name in seen:
            errors.append(f"duplicate name {name!r}")
        seen.add(name)
    return errors


def load_registry(path: Path | None = None) -> dict[str, Any]:
    path = path or registry_path()
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError) as error:
        log.warning("registry %s unreadable (%s); using no registry providers", path, error)
        return {"version": 1, "providers": []}
    if not isinstance(data, dict) or not isinstance(data.get("providers"), list):
        return {"version": 1, "providers": []}
    return data


def entry_key(entry: dict[str, Any], env: Mapping[str, str]) -> tuple[bool, str | None]:
    """(usable, key): an env-auth entry is usable only when its variable is set."""
    auth = entry.get("auth", "none")
    if auth == "none":
        return True, None
    if "bearer" in auth:
        return True, auth["bearer"]
    value = env.get(auth["env"])
    return bool(value), value or None


def provider_from_entry(entry: dict[str, Any], env: Mapping[str, str] | None = None,
                        *, include_inactive: bool = False) -> TemplateProvider | None:
    env = os.environ if env is None else env
    if validate_entry(entry):
        return None
    if not include_inactive and entry.get("status", "active") not in USABLE:
        return None
    usable, key = entry_key(entry, env)
    base_url = expand_base_url(entry["base_url"], env)
    if not usable or base_url is None:
        return None
    return TemplateProvider(entry["name"], base_url, resolve_template(entry), entry["models"], api_key=key,
                            smartness=entry.get("smartness", 30), headers=entry.get("headers"))


def registry_providers(data: dict[str, Any] | None = None, env: Mapping[str, str] | None = None) -> list[Provider]:
    data = load_registry() if data is None else data
    providers: list[Provider] = []
    for entry in data.get("providers", []):
        problems = validate_entry(entry)
        if problems:
            log.warning("skipping registry entry: %s", "; ".join(problems))
            continue
        provider = provider_from_entry(entry, env)
        if provider:
            providers.append(provider)
    return providers


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] != "--validate":
        print("usage: python -m free_llm_router.registry --validate [path]")
        return 2
    path = Path(args[1]) if len(args) > 1 else registry_path()
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError) as error:
        print(f"{path}: {error}")
        return 1
    errors = validate_registry(data)
    for error in errors:
        print(f"{path}: {error}")
    if not errors:
        usable = [e["name"] for e in data["providers"] if e.get("status", "active") in USABLE]
        print(f"{path}: OK, {len(data['providers'])} entries, {len(usable)} usable")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
