# AGENTS.md — gov-artifact-mcp

## Comandos

| Comando | Saída saudável (exemplo) |
| --- | --- |
| `make build` | `build ok` após `uv sync --extra dev` (ou `.venv` já instalado) |
| `make test` | `N passed` do pytest, exit 0 |
| `make lint` | `lint ok` (ruff se instalado; senão aviso de skip de sintaxe) |
| `make inspect` | `inspect ok`; mais `grok inspect --json` quando o CLI está no PATH |
| `make eval` | `eval ok` depois que os specs de eval parseiam e as asserções carregam |
| `make rollback-demo` | `rollback-demo ok` (runbook dry-run; sem mutação de dados) |

Se `make` não existir, rode `.venv/Scripts/python scripts/sdlc.py <target>` (Unix: `.venv/bin/python`).

## Convenções

- Dinheiro é `Decimal` ou string decimal. Nunca `float`.
- Chinese Wall: default-deny pelo `deal_id` armazenado. Ausente e não autorizado devolvem ambos `ARTIFACT_OR_DEAL_NOT_FOUND`.
- Chave do catálogo MCP: `gov_artifact`. Nomes de ferramenta: somente `[A-Za-z0-9_-]`.
- Sem segredos em prompts, logs ou commits. Tokens via `${GOV_MCP_DEV_TOKEN}` / `${env:GOV_MCP_DEV_TOKEN}`.
- Leituras e escritas por deal usam `cacheScope` não público.

## Arquitetura

- `src/gov_artifact_mcp/` — servidor FastMCP, auth JWT/demo, ACL, vault/scrub, cálculo Decimal, snapshots CVM/preço/SGS, linhagem, auditoria em cadeia de hashes, analytics DuckDB
- `tests/` — pytest adversarial offline
- `agents/` — clientes MCP persona roteirizados (não bots LLM) e gerações iteráveis de testadores em `agents/generations/`
- `fixtures/` — filing no formato CVM, mini ZIP DFP, preços, indexadores SGS, mocks de dataroom Atlas/Boreal
- `schema.sql` + `migrations/` — schema do control plane SQLite (v5)
- `intent/` — fatias verticais (`intent.md`, `spec.md`, `plan.md`)
- `evals/` — evals de regressão
- `docs/` — modelo de ameaça, fluxo SDLC, métricas, ADRs
- `.grok/` — config nativa Grok Build, hooks, sandbox, verifier
- `.agents/skills/` — skills consultivas (a aplicação está em hooks/testes/servidor)

## Erros comuns de agentes

- Usar `float` para dinheiro ou totais CPC
- Confiar em `deal_id`, `user_id` ou `role` do cliente
- Enfraquecer testes com `FIX_MODE=1`
- Commitar segredos ou tokens de demonstração em arquivos rastreados
- Tratar histórico Git ou OpenTelemetry como substituto de `audit_events` SHA-256

Regra: se um agente errar duas vezes, acrescente aqui.

## Verificação do trabalho

Antes de declarar pronto, rode `make lint` e `make test` e cole a saída. Se um teste falhar, corrija o código, não o teste.

## Fonte da verdade

Git (`intent/` + código) é autoritativo para artefatos de engenharia; issues e PRs apontam SHAs de commit. Em runtime: SQLite é o control plane de ACL, artefatos, linhagem e `audit_events`. DuckDB é uma visão opcional somente leitura sobre snapshots Parquet de artefatos publicados e nunca é autoridade de ACL. ZIPs brutos da CVM, arquivos de preço e extratos SGS são armazenados por SHA-256 em `data/`.
