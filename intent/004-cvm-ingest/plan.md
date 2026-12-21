# Plan: Ingestão CVM hasheada

- Status: draft
- Spec: `intent/004-cvm-ingest/spec.md`

## Arquivos que mudam

- `src/gov_artifact_mcp/cvm.py`
- `src/gov_artifact_mcp/market.py`
- `fixtures/cvm_dfp_mini.zip`
- `tests/test_cvm_ingest.py`

## Ordem de trabalho

1. Interpretar o ZIP empacotado.
2. Hashear e armazenar o snapshot.
3. Provar restatement.

## Riscos

- Misturar CON e IND numa versão.

## Prova

- `make lint`
- `make test`

## Divisão de worktree paralelo

Faixa de ingestão: `market.py`, `cvm.py`.
