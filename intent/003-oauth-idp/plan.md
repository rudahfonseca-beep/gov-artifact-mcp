# Plan: OAuth / IdP em loopback

- Status: draft
- Spec: `intent/003-oauth-idp/spec.md`

## Arquivos que mudam

- `src/gov_artifact_mcp/auth.py`
- `tests/test_oauth.py`
- `docs/adr/0002-oauth-loopback.md`

## Ordem de trabalho

1. Acrescentar o verificador JWT.
2. Manter modo demo para testes.
3. Provar que o Chinese Wall ainda vale sob JWT.

## Riscos

- Mapear o claim JWT errado para principal_id.

## Prova

- `make lint`
- `make test`

## Divisão de worktree paralelo

Só a faixa de auth: `auth.py`.
