# Regras do Bugbot

Opcional para Agents Window / Cloud Automations. A política canônica de revisão é [`REVIEW.md`](REVIEW.md).

Revise em três passagens: **Bugs**, **Segurança**, **Compliance**.

## Foco de segurança e contabilidade

- Chinese Wall: default-deny pelo `deal_id` armazenado; `ARTIFACT_OR_DEAL_NOT_FOUND` opaco; sem identidade vinda de args de ferramenta
- Segredos: só vault/env; scrubber nos caminhos de sucesso e erro; sem tokens em commits
- Auditoria: a cadeia SHA-256 de `audit_events` permanece no SQLite; Git/OTel não substituem
- Dinheiro: só `Decimal`; escala CVM; CON vs IND; identidade do balanço; 0 vs null vs N/A
- MCP: nomes de ferramenta `[A-Za-z0-9_-]`; chave de catálogo `gov_artifact`; `cacheScope` de dados de deal não público

## Severidade

- **Importante**: correção, segurança, compliance ou desvio de plano
- **Nit**: só estilo; teto de 5 nits e o restante como contagem

Exclua arquivos gerados e checagens já aplicadas pelo CI.

O agente que escreveu o código não pode aprovar a própria mudança. O merge exige aprovação humana.
