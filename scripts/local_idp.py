"""IdP OIDC em loopback para a estação da boutique. Sem segredos no Git."""

from __future__ import annotations

import argparse
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from joserfc import jwt
from joserfc.jwk import RSAKey

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "ops" / "idp" / "config.json"
KEY_DIR = ROOT / "data" / "idp"
PRIVATE_JWK = KEY_DIR / "private.jwk.json"
PUBLIC_JWKS = KEY_DIR / "jwks.json"
TOKENS_PATH = KEY_DIR / "tokens.json"
TOKEN_TTL_SECONDS = 8 * 60 * 60


def load_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def ensure_keys() -> RSAKey:
    KEY_DIR.mkdir(parents=True, exist_ok=True)
    if PRIVATE_JWK.is_file():
        key = RSAKey.import_key(json.loads(PRIVATE_JWK.read_text(encoding="utf-8")))
    else:
        key = RSAKey.generate_key(2048)
        PRIVATE_JWK.write_text(json.dumps(key.as_dict(private=True), indent=2) + "\n", encoding="utf-8")
    public = key.as_dict(private=False)
    public.update({"kid": key.thumbprint(), "use": "sig", "alg": "RS256"})
    PUBLIC_JWKS.write_text(json.dumps({"keys": [public]}, indent=2) + "\n", encoding="utf-8")
    return key


def mint_token(principal_id: str, key: RSAKey | None = None) -> str:
    config = load_config()
    allowed = set(config["principals"])
    if principal_id not in allowed:
        raise ValueError(f"principal desconhecido: {principal_id}")
    key = key or ensure_keys()
    now = int(time.time())
    header = {"alg": "RS256", "kid": key.thumbprint()}
    claims = {
        "sub": principal_id,
        "iss": config["issuer"],
        "aud": config["audience"],
        "scope": config["scope"],
        "iat": now,
        "exp": now + TOKEN_TTL_SECONDS,
    }
    return jwt.encode(header, claims, key)


def mint_all() -> dict[str, str]:
    key = ensure_keys()
    tokens = {principal_id: mint_token(principal_id, key) for principal_id in load_config()["principals"]}
    TOKENS_PATH.write_text(json.dumps(tokens, indent=2) + "\n", encoding="utf-8")
    return tokens


def openid_configuration() -> dict:
    config = load_config()
    issuer = config["issuer"]
    return {
        "issuer": issuer,
        "jwks_uri": config["jwks_uri"],
        "token_endpoint": f"{issuer}/token",
        "authorization_endpoint": f"{issuer}/authorize",
        "response_types_supported": ["token"],
        "subject_types_supported": ["public"],
        "id_token_signing_alg_values_supported": ["RS256"],
        "grant_types_supported": ["client_credentials"],
        "scopes_supported": [config["scope"]],
    }


class IdpHandler(BaseHTTPRequestHandler):
    server_version = "gov-local-idp/1.0"

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))

    def _json(self, code: int, payload: dict) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in {"/health", "/"}:
            self._json(200, {"ok": True, "idp": "local-loopback"})
            return
        if path == "/.well-known/openid-configuration":
            self._json(200, openid_configuration())
            return
        if path == "/jwks":
            ensure_keys()
            self._json(200, json.loads(PUBLIC_JWKS.read_text(encoding="utf-8")))
            return
        self._json(404, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path != "/token":
            self._json(404, {"error": "not_found"})
            return
        length = int(self.headers.get("Content-Length") or "0")
        raw = self.rfile.read(length) if length else b""
        principal_id = ""
        content_type = (self.headers.get("Content-Type") or "").split(";")[0].strip()
        if content_type == "application/json" and raw:
            payload = json.loads(raw.decode("utf-8"))
            principal_id = str(payload.get("sub") or payload.get("principal_id") or "")
        else:
            form = parse_qs(raw.decode("utf-8"))
            principal_id = (form.get("sub") or form.get("principal_id") or [""])[0]
        try:
            token = mint_token(principal_id)
        except ValueError as exc:
            self._json(400, {"error": "invalid_principal", "detail": str(exc)})
            return
        self._json(
            200,
            {
                "access_token": token,
                "token_type": "Bearer",
                "expires_in": TOKEN_TTL_SECONDS,
                "scope": load_config()["scope"],
            },
        )


def serve(host: str, port: int) -> None:
    ensure_keys()
    mint_all()
    httpd = ThreadingHTTPServer((host, port), IdpHandler)
    print(f"idp local em http://{host}:{port}", flush=True)
    httpd.serve_forever()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="IdP OIDC local em loopback")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ensure")
    mint = sub.add_parser("mint")
    mint.add_argument("principal_id")
    sub.add_parser("mint-all")
    serve_cmd = sub.add_parser("serve")
    serve_cmd.add_argument("--host", default=None)
    serve_cmd.add_argument("--port", type=int, default=None)
    args = parser.parse_args(argv)
    config = load_config()
    if args.cmd == "ensure":
        ensure_keys()
        print(f"chaves em {KEY_DIR}")
        return 0
    if args.cmd == "mint":
        print(mint_token(args.principal_id))
        return 0
    if args.cmd == "mint-all":
        mint_all()
        print(f"tokens gravados em {TOKENS_PATH}")
        return 0
    host = args.host or config["bind"]
    port = args.port or int(config["port"])
    if host not in {"127.0.0.1", "localhost"}:
        raise SystemExit("IdP local so escuta em loopback")
    serve(host, port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
