# Plan: Endurecimento MCP e completude do spread

- Status: draft
- Spec: `intent/002-mcp-hardening/spec.md`

## Arquivos que mudam

- `src/gov_artifact_mcp/server.py`
- `src/gov_artifact_mcp/service.py`
- `tests/test_http_bearer.py`
- `tests/test_hardening.py`

## Ordem de trabalho

1. Pinar cacheScope privado.
2. Acrescentar testes de mismatch de header e discover.
3. Honrar presence e versões de restatement.

## Riscos

- Tratar cacheScope como substituto de ACL.

## Prova

- `make lint`
- `make test`

## Divisão de worktree paralelo

Mantenha `server.py` em um único worktree.
