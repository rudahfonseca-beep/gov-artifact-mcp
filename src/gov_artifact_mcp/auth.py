from __future__ import annotations

import os
from urllib.parse import urlparse

from fastmcp.server.auth.providers.jwt import JWTVerifier, StaticTokenVerifier

PERSONA_ENV = {
    "analyst_A": ("GOV_TOKEN_ANALYST_A", "demo-analyst-a-token"),
    "analyst_B": ("GOV_TOKEN_ANALYST_B", "demo-analyst-b-token"),
    "md": ("GOV_TOKEN_MD", "demo-md-token"),
    "compliance": ("GOV_TOKEN_COMPLIANCE", "demo-compliance-token"),
}


def demo_enabled() -> bool:
    return os.environ.get("GOV_DEMO", "0") == "1"


def persona_tokens() -> dict[str, str]:
    tokens: dict[str, str] = {}
    for principal_id, (env_name, demo_value) in PERSONA_ENV.items():
        value = os.environ.get(env_name)
        if not value:
            if not demo_enabled():
                raise RuntimeError(f"{env_name} ausente; defina GOV_DEMO=1 só para demo local")
            value = demo_value
        tokens[principal_id] = value
    if len(set(tokens.values())) != len(tokens):
        raise RuntimeError("tokens de persona devem ser únicos")
    return tokens


def build_verifier() -> StaticTokenVerifier | JWTVerifier:
    if demo_enabled():
        mapping = {}
        for principal_id, token in persona_tokens().items():
            mapping[token] = {
                "client_id": principal_id,
                "scopes": ["gov:use"],
            }
        return StaticTokenVerifier(tokens=mapping, required_scopes=["gov:use"])
    public_key = os.environ.get("GOV_OIDC_PUBLIC_KEY")
    jwks_uri = os.environ.get("GOV_OIDC_JWKS_URI")
    issuer = os.environ.get("GOV_OIDC_ISSUER")
    audience = os.environ.get("GOV_OIDC_AUDIENCE")
    if not issuer or not audience or not (public_key or jwks_uri):
        raise RuntimeError(
            "auth de produção exige GOV_OIDC_ISSUER, GOV_OIDC_AUDIENCE e GOV_OIDC_JWKS_URI ou GOV_OIDC_PUBLIC_KEY"
        )
    kwargs: dict = {
        "issuer": issuer,
        "audience": audience,
        "required_scopes": ["gov:use"],
        "algorithm": os.environ.get("GOV_OIDC_ALG", "RS256"),
    }
    if public_key:
        kwargs["public_key"] = public_key
    else:
        kwargs["jwks_uri"] = jwks_uri
        kwargs["ssrf_safe"] = _jwks_ssrf_safe(jwks_uri)
    return JWTVerifier(**kwargs)


def _jwks_ssrf_safe(jwks_uri: str) -> bool:
    override = os.environ.get("GOV_OIDC_SSRF_SAFE")
    if override is not None:
        return override == "1"
    host = (urlparse(jwks_uri).hostname or "").lower()
    return host not in {"127.0.0.1", "localhost", "::1"}


def principal_from_access_token(access_token: object) -> str:
    subject = getattr(access_token, "subject", None)
    claims = getattr(access_token, "claims", None) or {}
    claim_name = os.environ.get("GOV_OIDC_PRINCIPAL_CLAIM", "sub")
    mapped = None
    if isinstance(claims, dict):
        mapped = claims.get(claim_name)
    principal = mapped or subject or getattr(access_token, "client_id", None)
    if not principal:
        raise RuntimeError("token sem claim de principal")
    return str(principal)
