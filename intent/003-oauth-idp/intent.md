# Intent: OAuth / IdP em loopback

- Status: signed
- Owner: [dono de política nomeado]
- Slice id: 003-oauth-idp

## Problema

Tokens estáticos de demonstração não são autenticação de produção.

## Resultado proposto

O serve de produção verifica JWTs de um IdP do operador. Tokens de demonstração permanecem disponíveis só quando `GOV_DEMO=1`.

Nesta estação o IdP é o emissor OIDC em loopback `http://127.0.0.1:8788`, pinado em `ops/idp/config.json`. O servidor valida `GOV_OIDC_JWKS_URI`, `GOV_OIDC_ISSUER` e `GOV_OIDC_AUDIENCE=gov-artifact-mcp`. O `sub` do JWT mapeia para `analyst_A`, `analyst_B`, `md` ou `compliance`. A chave privada fica em `data/idp/` e não entra no Git.

## Usuários/sistemas afetados

- Usuários: analyst, md, compliance, maintainer
- Sistemas: `auth.py`, `server.py`, `scripts/local_idp.py`, modelo de ameaça

## Restrições

- Permanecer em loopback. Não confiar em campos de identidade do cliente.
- Fatia assinada pelo operador.

## Perguntas em aberto

- Nenhuma. Um IdP corporativo pode substituir o emissor local depois, desde que publique JWKS RS256 e audience `gov-artifact-mcp`.
