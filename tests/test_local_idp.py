import importlib.util
from pathlib import Path

from gov_artifact_mcp.auth import _jwks_ssrf_safe
from joserfc import jwt
from joserfc.jwk import RSAKey

ROOT = Path(__file__).resolve().parents[1]


def _load_idp():
    spec = importlib.util.spec_from_file_location("local_idp", ROOT / "scripts" / "local_idp.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_local_idp_mints_persona_jwt():
    idp = _load_idp()
    token = idp.mint_token("analyst_A")
    key = RSAKey.import_key(idp.ensure_keys().as_dict(private=False))
    claims = jwt.decode(token, key).claims
    assert claims["sub"] == "analyst_A"
    assert claims["iss"] == "http://127.0.0.1:8788"
    assert claims["aud"] == "gov-artifact-mcp"
    assert claims["scope"] == "gov:use"


def test_local_idp_rejects_unknown_principal():
    idp = _load_idp()
    try:
        idp.mint_token("stranger")
    except ValueError as exc:
        assert "desconhecido" in str(exc)
    else:
        raise AssertionError("principal desconhecido deveria falhar")


def test_loopback_jwks_disables_ssrf_by_default(monkeypatch):
    monkeypatch.delenv("GOV_OIDC_SSRF_SAFE", raising=False)
    assert _jwks_ssrf_safe("http://127.0.0.1:8788/jwks") is False
    assert _jwks_ssrf_safe("https://idp.example/jwks") is True
