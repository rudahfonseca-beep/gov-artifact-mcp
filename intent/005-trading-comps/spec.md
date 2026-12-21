# Spec: trading_comps

- Status: draft
- Intent: `intent/005-trading-comps/intent.md`
- Versões de prompt/skill usadas: `cpc-ifrs-accounting`, `chinese-wall-security`

## Requisitos

1. Snapshot de preço ausente falha fechado.
2. Múltiplos são células Decimal com linhagem ao snapshot de preço.
3. Leituras entre deals permanecem opacas.

## Desenho

Peers vêm de `fixtures/comps_peers.json`. Cotações vêm de `fixtures/prices.json` ou `GOV_PRICE_SNAPSHOT`.

## Preocupações sinalizadas / conflitos de política

- Preços públicos dentro de um artefato de deal ainda são MNPI.
