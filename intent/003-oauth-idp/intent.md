# Intent: OAuth / IdP em loopback

- Status: draft
- Owner: [dono de política nomeado]
- Slice id: 003-oauth-idp

## Problema

Tokens estáticos de demonstração não são autenticação de produção.

## Resultado proposto

O serve de produção verifica JWTs de um IdP do operador. Tokens de demonstração permanecem disponíveis só quando `GOV_DEMO=1`.

## Usuários/sistemas afetados

- Usuários: analyst, md, compliance, maintainer
- Sistemas: `auth.py`, `server.py`, modelo de ameaça

## Restrições

- Permanecer em loopback. Não confiar em campos de identidade do cliente.
- A fatia permanece draft até um humano assinar.

## Perguntas em aberto

- Qual IdP a boutique vai operar.
