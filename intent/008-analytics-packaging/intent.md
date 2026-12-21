# Intent: Analytics somente leitura e empacotamento

- Status: draft
- Owner: [dono de política nomeado]
- Slice id: 008-analytics-packaging

## Problema

Artefatos publicados precisam de analytics filtrado por membership e de exportação local de linhagem. Os docs do operador ainda descreviam o demo v0.1.

## Resultado proposto

DuckDB lê snapshots Parquet de artefatos publicados sem virar autoridade de ACL. O README descreve serve OAuth em loopback.

## Usuários/sistemas afetados

- Usuários: md, analyst, maintainer
- Sistemas: `analytics.py`, `lineage.py`, docs

## Restrições

- DuckDB é opcional e somente leitura. UI de cockpit permanece fora de escopo.
- A fatia permanece draft até um humano assinar.

## Perguntas em aberto

- Nenhuma.
