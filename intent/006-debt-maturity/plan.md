# Plan: debt_maturity

- Status: draft
- Spec: `intent/006-debt-maturity/spec.md`

## Arquivos que mudam

- `src/gov_artifact_mcp/debt.py`
- `src/gov_artifact_mcp/service.py`
- `tests/test_comps_debt.py`

## Ordem de trabalho

1. Carregar book e snapshot de indexador.
2. Calcular saldos indexados com Decimal.
3. Reusar ACL e publicação.

## Riscos

- Inventar matemática de indexador fora de Decimal.

## Prova

- `make lint`
- `make test`

## Divisão de worktree paralelo

Faixa de blueprint: `debt.py`.
