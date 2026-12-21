# PLAN.md — gov-artifact-mcp

## Decisão

O produto é o servidor MCP operado pela boutique. Ele persiste três tipos de artefato sob ACL Chinese Wall no servidor, scrubbing de vault, linhagem Decimal, publicação four-eyes e auditoria em cadeia de hashes. O Streamable HTTP em loopback usa OAuth/IdP em produção e tokens de demonstração somente com `GOV_DEMO=1`. Sem cockpit e sem MCP Apps.

## Produto

1. ACL Chinese Wall por `deal_id` armazenado, default-deny.
2. Credenciais ficam fora do prompt (`SecretVault` + `OutputScrubber`).
3. Linhagem por célula.

Blueprints: `financial_spread` industrial, `trading_comps` a partir de snapshots de preço hasheados, `debt_maturity` a partir de snapshots de indexadores do BCB.

## Padrões travados

- Personas: `analyst_A` (Atlas), `analyst_B` (Boreal), `md` (checker + auditoria do deal), `compliance` (auditoria só de metadados).
- Transporte: Streamable HTTP em `127.0.0.1` com `cache_scope="private"`.
- Pin `fastmcp>=4.2.10,<5`, Python `>=3.11`, `host_origin_protection=True`.
- Autenticação de produção: JWT/JWKS. `GOV_DEMO=1` mantém tokens estáticos para testes offline.
- ACL em Python. Histórico de membership (`valid_from` / `valid_to`). Tickets de wall-cross são concessões com prazo.
- SQLite WAL. Dinheiro como `Decimal` em TEXT. Auditoria em cadeia de hashes, triggers append-only, `BEGIN IMMEDIATE`.
- Migrações numeradas até o schema v5.
- Buscas ao vivo de CVM e BCB são no servidor e com allowlist. Testes usam snapshots gravados.
- Publicação: o analista submete `pending_review`; um `md` distinto publica.
- DuckDB lê snapshots Parquet de artefatos publicados após checagem de membership. DuckDB não é autoridade de ACL.
- Pytest adversarial offline.

## Fora de escopo

UI de cockpit, MCP Apps, CIMD/SEP-990 salvo se um IdP exigir, bind em rede compartilhada, Docker como requisito, Cedar/OpenFGA/OpenBao, runtime OpenLineage, Inspect AI, vídeo.

## Fatias

| Fatia | Escopo | Concluída quando |
| --- | --- | --- |
| 001 | ACL + auditoria | Erros opacos entre deals; a cadeia de hashes verifica |
| 002 | Endurecimento MCP | cacheScope privado, mismatch de header, presence, restatement |
| 003 | OAuth / IdP | JWT inválido rejeitado; modo demo ainda passa nos testes HTTP |
| 004 | Ingestão CVM hasheada | Spread de snapshot mantém escala Decimal e cisão CON/IND |
| 005 | `trading_comps` | Preço ausente falha fechado; preço float rejeitado |
| 006 | `debt_maturity` | Pins de indexador; saldos indexados em Decimal |
| 007 | Wall-cross | Ticket expirado nega a próxima leitura |
| 008 | Analytics + empacotamento | Analytics de deal alheio permanece opaco; docs do operador batem com OAuth em loopback |

Os arquivos de intent permanecem draft até um humano assinar.

## Fronteira de confiança

O cliente MCP e o modelo não são confiáveis. Argumentos de ferramenta nunca carregam `user_id`, `role` ou `created_by`. O bearer token é a única identidade. O `deal_id` no cliente é uma dica; a autorização usa o deal gravado no artefato, na versão ou na célula. Compliance vê metadados de auditoria hasheados, não codinomes, títulos, notas ou valores de célula.

## Aceite

- Token inválido falha. `analyst_A` lista somente Atlas. Leituras de Boreal permanecem `ARTIFACT_OR_DEAL_NOT_FOUND`.
- Spread CVM de fixture ou snapshot fecha o balanço e pina `VERSAO` / CON / IND / escala.
- `trading_comps` e `debt_maturity` publicam por four-eyes, só Decimal, com linhagem de célula.
- Wall-cross expira. A auditoria de compliance permanece só metadados.
- DuckDB não contorna membership.
- Os testes rodam sem rede.
