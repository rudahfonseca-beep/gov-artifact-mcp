# Intent: Ingestão CVM hasheada

- Status: draft
- Owner: [dono de política nomeado]
- Slice id: 004-cvm-ingest

## Problema

Spreads hoje carregam um fixture sintético. Produção precisa de snapshots DFP da CVM hasheados sem tratar a CVM remota como ledger.

## Resultado proposto

`MarketDataSource` consegue carregar spreads CON/IND de um ZIP CVM hasheado. Restatements abrem um rascunho novo.

## Usuários/sistemas afetados

- Usuários: analyst, maintainer
- Sistemas: `cvm.py`, `market.py`, `data/cvm_snapshots`

## Restrições

- Testes permanecem offline. Busca ao vivo tem allowlist só para `dados.cvm.gov.br`.
- A fatia permanece draft até um humano assinar.

## Perguntas em aberto

- Nenhuma.
