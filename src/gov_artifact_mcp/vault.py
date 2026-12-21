from __future__ import annotations

import base64
import os
from urllib.parse import quote

from gov_artifact_mcp.contracts import SecretVault

_PREFIX = "GOV_SECRET_"
REDACTED = "[REDACTED]"


class EnvVault:
    def get(self, name: str) -> str | None:
        return os.environ.get(_PREFIX + name)

    def names(self) -> list[str]:
        return sorted(key[len(_PREFIX) :] for key in os.environ if key.startswith(_PREFIX))

    def values(self) -> list[str]:
        found: list[str] = []
        for name in self.names():
            value = self.get(name)
            if value:
                found.append(value)
        return found


def scrub_text(text: str, secrets: list[str] | None = None) -> str:
    vault = EnvVault()
    needles = secrets if secrets is not None else vault.values()
    redacted = text
    variants: list[str] = []
    for secret in needles:
        if not secret:
            continue
        variants.extend(_variants(secret))
    for needle in sorted(set(variants), key=len, reverse=True):
        if needle:
            redacted = redacted.replace(needle, REDACTED)
    return redacted


def scrub(value: object, secrets: list[str] | None = None) -> object:
    if isinstance(value, str):
        return scrub_text(value, secrets)
    if isinstance(value, dict):
        return {str(k): scrub(v, secrets) for k, v in value.items()}
    if isinstance(value, list):
        return [scrub(item, secrets) for item in value]
    if isinstance(value, tuple):
        return tuple(scrub(item, secrets) for item in value)
    return value


def _variants(secret: str) -> list[str]:
    raw = secret
    b64 = base64.b64encode(raw.encode("utf-8")).decode("ascii")
    b64url = base64.urlsafe_b64encode(raw.encode("utf-8")).decode("ascii")
    return [
        raw,
        quote(raw, safe=""),
        quote(raw, safe="/"),
        b64,
        b64.rstrip("="),
        b64url,
        b64url.rstrip("="),
        raw.encode("unicode_escape").decode("ascii"),
    ]


def assert_vault_protocol(vault: SecretVault) -> SecretVault:
    return vault
