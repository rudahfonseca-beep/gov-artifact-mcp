# Plan: trading_comps

- Status: draft
- Spec: `intent/005-trading-comps/spec.md`

## Arquivos que mudam

- `src/gov_artifact_mcp/comps.py`
- `src/gov_artifact_mcp/service.py`
- `tests/test_comps_debt.py`

## Ordem de trabalho

1. Carregar cotações hasheadas.
2. Persistir múltiplos e pins.
3. Reusar publicação e ACL.

## Riscos

- Preços float entrando por números JSON.

## Prova

- `make lint`
- `make test`

## Divisão de worktree paralelo

Faixa de blueprint: `comps.py`.
