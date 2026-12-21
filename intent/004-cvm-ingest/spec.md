# Spec: Ingestão CVM hasheada

- Status: draft
- Intent: `intent/004-cvm-ingest/intent.md`
- Versões de prompt/skill usadas: `cpc-ifrs-accounting`

## Requisitos

1. Interpretar ZIP DFP da CVM BPA/BPP/DRE com escala Decimal.
2. Pinar `source_sha256`.
3. Restatement não muta versão publicada.

## Desenho

O padrão permanece o fixture sintético. `GOV_MARKET_SOURCE=snapshot|live` seleciona CVM.

## Preocupações sinalizadas / conflitos de política

- CVM ao vivo é dado público; artefatos de deal permanecem MNPI.
