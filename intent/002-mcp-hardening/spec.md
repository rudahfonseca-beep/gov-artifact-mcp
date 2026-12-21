# Spec: Endurecimento MCP e completude do spread

- Status: draft
- Intent: `intent/002-mcp-hardening/intent.md`
- Versões de prompt/skill usadas: `mcp-2026-compliance`, `cpc-ifrs-accounting`, `AGENTS.md`

## Requisitos

1. FastMCP pina `cache_scope="private"`.
2. Mismatch de `Mcp-Method` devolve HTTP 400 / `-32020`.
3. Presence suporta `NULL`, `NOT_APPLICABLE` e `MISSING_ACCOUNT` sem coercer para zero.
4. `open_artifact_version` cria um rascunho novo a partir de um pai publicado.
5. A linhagem grava `tool_call_id` quando o contexto MCP tem um.

## Desenho

Implementado em `server.py`, `service.py` e testes. O intent permanece draft até assinatura humana.

## Preocupações sinalizadas / conflitos de política

- Hints de cache no servidor aplicam-se a métodos MCP cacheáveis; payloads de ferramenta continuam atrás de autorização.
