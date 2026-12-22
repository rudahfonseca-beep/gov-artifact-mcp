# ADR-0002 — OAuth / IdP em loopback

- Status: aceito
- Data: 2026-12-20

## Contexto

A v0.1 usava tokens bearer estáticos de demonstração. O produto completo mantém o modelo de estação da boutique: Streamable HTTP em `127.0.0.1`, com identidade de produção vinda de um IdP OIDC.

## Decisão

- O bind permanece `127.0.0.1` com `host_origin_protection=True`.
- A autenticação de produção é o `JWTVerifier` do FastMCP usando `GOV_OIDC_JWKS_URI` ou `GOV_OIDC_PUBLIC_KEY`, mais `GOV_OIDC_ISSUER` e `GOV_OIDC_AUDIENCE`.
- O `sub` do JWT (ou `GOV_OIDC_PRINCIPAL_CLAIM`) mapeia para `principals.principal_id`. Principais desconhecidos ou desabilitados falham fechado.
- `GOV_DEMO=1` mantém `StaticTokenVerifier` para testes offline e agentes persona.
- CIMD / SEP-990 permanecem adiados salvo se o IdP escolhido exigir.
- Nesta estação o IdP pinado é o emissor local `http://127.0.0.1:8788` (`ops/idp/config.json`). A chave privada fica em `data/idp/` e não entra no Git. JWKS em loopback desliga SSRF HTTPS-only, salvo `GOV_OIDC_SSRF_SAFE=1`.

## Consequências

- Tokens de demonstração continuam segredos copiáveis e não são autenticação de produção.
- Callbacks OAuth de Desktop permanecem `http://localhost:8787/callback` e `https://www.cursor.com/agents/mcp/oauth/callback`.
- Tokens em `~/.grok/mcp_credentials.json` continuam risco residual de texto local.
