# Spec: Analytics somente leitura e empacotamento

- Status: draft
- Intent: `intent/008-analytics-packaging/intent.md`
- Versões de prompt/skill usadas: `chinese-wall-security`, `AGENTS.md`

## Requisitos

1. Consultas de analytics exigem membership no deal pedido.
2. O exportador de linhagem grava pacotes hasheados.
3. Docs descrevem OAuth, snapshots e os três blueprints.

## Desenho

A publicação grava um snapshot Parquet por deal. `query_published_analytics` lê só aquele deal depois da ACL.

## Preocupações sinalizadas / conflitos de política

- Arquivos Parquet em disco herdam as permissões de SO da conta do operador.
