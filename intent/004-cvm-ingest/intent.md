# Intent: Ingestão CVM hasheada

- Status: signed
- Owner: [dono de política nomeado]
- Slice id: 004-cvm-ingest

## Problema

Spreads hoje carregam um fixture sintético. Produção precisa de snapshots DFP da CVM hasheados sem tratar a CVM remota como ledger. O dump anual já está no disco; não é necessário baixar de novo.

## Resultado proposto

`MarketDataSource` consegue carregar spreads CON/IND de um ZIP CVM hasheado. Restatements abrem um rascunho novo.

A fonte de produção nesta estação é o ZIP DFP já depositado em:

`F:\Archive\Dev\python\DecifraCR\data\raw\dfp\dfp_cia_aberta_2024.zip`

SHA-256: `b46123d75ee881c774a8661692f167c0cc2a141baf25f901cd5f4e98f12f7a91`

O operador aponta o servidor com:

- `GOV_MARKET_SOURCE=snapshot`
- `GOV_CVM_SNAPSHOT=F:\Archive\Dev\python\DecifraCR\data\raw\dfp\dfp_cia_aberta_2024.zip`

Na primeira leitura o processo copia o ZIP para `data/cvm_snapshots/<sha256>.zip` e pina esse hash no `filing_pin`. O ledger continua sendo o SQLite deste repositório. O dump do outro projeto entra só como fonte pública hasheada.

ZIPs irmãos no mesmo diretório (`2020`–`2025`) têm o mesmo formato CVM. `dfp_cia_aberta_2026.zip` ainda está incompleto e não serve como snapshot de produção. ITR não entra nesta fatia.

## Usuários/sistemas afetados

- Usuários: analyst, maintainer
- Sistemas: `cvm.py`, `market.py`, `data/cvm_snapshots`, dump DFP em disco

## Restrições

- Testes permanecem offline com o fixture sintético e `fixtures/cvm_dfp_mini.zip`.
- Busca ao vivo tem allowlist só para `dados.cvm.gov.br` e fica como fallback se o ZIP local faltar.
- Não copiar os ZIPs anuais para o Git.
- Os deals seed Atlas e Boreal usam CNPJ sintético e continuam no fixture. Um deal com o dump real precisa de `issuer_cnpj` presente naquele DFP.
- CON e IND não se misturam numa versão. Valores permanecem Decimal; `ESCALA_MOEDA=MIL` escala ×1000.
- Fatia assinada pelo operador.

## Perguntas em aberto

- Nenhuma.
