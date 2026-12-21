# Spec: OAuth / IdP em loopback

- Status: draft
- Intent: `intent/003-oauth-idp/intent.md`
- Versões de prompt/skill usadas: `mcp-2026-compliance`, `chinese-wall-security`

## Requisitos

1. O verificador de produção é JWT/JWKS.
2. O subject do JWT mapeia para `principals.principal_id`.
3. `GOV_DEMO=1` mantém tokens estáticos para testes.

## Desenho

Veja ADR-0002. `auth.build_verifier` escolhe modo demo ou JWT.

## Preocupações sinalizadas / conflitos de política

- Credenciais OAuth de Desktop permanecem texto local com permissão só do dono no Unix.
