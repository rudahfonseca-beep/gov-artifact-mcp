# Intent: ACL, vault e auditoria em cadeia de hashes

- Status: draft
- Owner: [dono de política nomeado]
- Slice id: 001-acl-and-audit

## Problema

Um servidor MCP governado para trabalho brasileiro de M&A não pode confiar no modelo host. Dados de deal, segredos de conectores e integridade da auditoria devem ficar no servidor. A v0.1 já implementa os controles centrais; esta fatia registra o contrato, as lacunas restantes e os gates de prova SDLC antes de novos blueprints.

## Resultado proposto

Assinatura humana de que a fatia vertical inicial é a fonte da verdade para:

1. ACL herdada do deal (Chinese Wall) com erros opacos
2. Segredos fora do prompt via `SecretVault` / vault de env e scrubbing de saída
3. `audit_events` append-only em cadeia de hashes

## Usuários/sistemas afetados

- Usuários: `analyst_A`, `analyst_B`, `md`, `compliance`, maintainer
- Sistemas: `acl.py`, `auth.py`, `vault.py`, `audit.py`, `service.py`, `server.py`, `schema.sql`, `tests/test_acl.py`, `tests/test_scrubber.py`, `tests/test_publish_audit.py`

## Restrições

- Permanecer na v0.1: só `financial_spread`, HTTP em loopback, tokens bearer de demonstração
- Default-deny pelo `deal_id` armazenado; nunca confiar em campos de identidade do cliente
- Valores permanecem `Decimal`; a cadeia de auditoria permanece no SQLite, não no Git nem no OTel
- A fatia permanece `draft` até um humano assinar

## Perguntas em aberto

- Quando pinar `cacheScope` explícito não público em resultados MCP por deal
- Quando acrescentar checagens de header MCP `2026-07-28` / `server/discover` além dos padrões atuais do FastMCP
