# Spec: debt_maturity

- Status: draft
- Intent: `intent/006-debt-maturity/intent.md`
- Versões de prompt/skill usadas: `cpc-ifrs-accounting`

## Requisitos

1. Instrumentos carregam indexador, principal, spread e vencimento.
2. Cada célula derivada pina o hash do snapshot do indexador.
3. Leituras entre deals permanecem opacas.

## Desenho

A fonte padrão de indexador é `fixtures/sgs_indexers.json`. Busca BCB ao vivo tem allowlist para `api.bcb.gov.br` para snapshots posteriores do operador.

## Preocupações sinalizadas / conflitos de política

- Fixtures sintéticos de indexador não substituem um extrato SGS datado.
