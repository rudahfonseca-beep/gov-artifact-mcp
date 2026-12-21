# Plan: Analytics somente leitura e empacotamento

- Status: draft
- Spec: `intent/008-analytics-packaging/spec.md`

## Arquivos que mudam

- `src/gov_artifact_mcp/analytics.py`
- `src/gov_artifact_mcp/lineage.py`
- `README.md`
- `docs/threat-model.md`

## Ordem de trabalho

1. Gravar Parquet na publicação.
2. Gatear analytics por membership.
3. Atualizar docs do operador.

## Riscos

- Consultar Parquet sem checagem de ACL.

## Prova

- `make lint`
- `make test`

## Divisão de worktree paralelo

Não compartilhe `server.py` com outro worktree.
