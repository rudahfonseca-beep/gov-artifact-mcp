---
name: chinese-wall-security
description: Aplica Chinese Wall default-deny, erros opacos, scrubbing de vault e imutabilidade da auditoria. Use ao editar ACL, auth, vault, audit, linhagem, membership de deal, publicação ou qualquer ferramenta MCP que leia ou grave dados de deal.
---

# Segurança Chinese Wall

Dono da política: [dono de política nomeado]

Esta skill é **consultiva**. A aplicação determinística está em hooks, testes e código do servidor. O Grok Build não aplica o campo `allowed-tools` do Claude dentro de skills.

## Regras

- Default-deny por `deal_id`. Resolva o deal a partir do artefato, versão ou célula armazenados. O `deal_id` do cliente é só uma dica.
- Ausente e não autorizado devem compartilhar `ARTIFACT_OR_DEAL_NOT_FOUND`. Não vaze existência.
- Nunca tome `user_id`, `role` ou `created_by` de argumentos de ferramenta. A identidade é o bearer token.
- `list_deals` devolve só memberships ativas do principal autenticado.
- Linhagem entre deals é proibida. `get_cell_lineage` autoriza a partir do deal da célula armazenada.
- Segredos ficam fora do prompt. Carregue `GOV_SECRET_*` via vault. Faça scrub de formas bruta, URL-encoded e Base64 nos caminhos de sucesso e erro.
- Pontos cegos de encoding: um segredo que o processo nunca carregou, um segredo partido entre campos ou um encoding novo não serão redigidos. Não trate o scrubber como prova.
- `audit_events` é cadeia SHA-256 append-only no SQLite. Não substitua por histórico Git, threads de PR ou OpenTelemetry.
- Auditoria de compliance é só metadados: hora, ferramenta, resultado, refs hasheadas. Sem codinomes, títulos, notas ou valores de célula.
- Maker-checker: submit do analista → `pending_review`; um `md` distinto publica. Não use MRTR síncrono como auto-aprovação do analista.

## Não faça

- Devolver erro distinto de "forbidden" vs "not found" em leituras entre deals
- Registrar tokens, segredos de dataroom ou MNPI na saída do agente
- Enfraquecer `tests/test_acl.py` ou testes adversariais relacionados durante um bugfix (`FIX_MODE=1`)
