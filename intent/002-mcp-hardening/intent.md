# Intent: Endurecimento MCP e completude do spread

- Status: draft
- Owner: [dono de política nomeado]
- Slice id: 002-mcp-hardening

## Problema

A v0.1 deixou incompletos o cacheScope MCP, testes de regressão de mismatch de header, valores de presence, rascunhos de restatement e `tool_call_id` na linhagem.

## Resultado proposto

Resultados MCP por deal permanecem privados. Mismatch de header falha fechado. Spreads honram 0 / null / N/A. Versões publicadas restated viram rascunhos novos.

## Usuários/sistemas afetados

- Usuários: analyst, md, compliance, maintainer
- Sistemas: `server.py`, `service.py`, `schema.sql`, testes, evals

## Restrições

- Não enfraquecer Chinese Wall, dinheiro Decimal ou `audit_events` em cadeia de hashes.
- A fatia permanece draft até um humano assinar.

## Perguntas em aberto

- Nenhuma para esta fatia.
