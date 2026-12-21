# Plan: [título]

- Status: draft
- Spec: [caminho para spec.md]

## Arquivos que mudam

- `[caminho]` — [por quê]

## Ordem de trabalho

1. [Passo]
2. [Passo]

## Riscos

- [Risco e mitigação]

## Prova

- `make lint`
- `make test`
- [checagem específica da fatia]

## Divisão de worktree paralelo

Mantenha arquivos disjuntos. Faixas sugeridas: `acl.py`/`auth.py`, `vault.py`, `spread.py`/`calc.py`/`money.py`, `server.py`.
