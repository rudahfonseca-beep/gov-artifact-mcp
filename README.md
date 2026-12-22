# gov-artifact-mcp

Servidor MCP governado para boutiques brasileiras de M&A. O processo escuta em loopback, persiste artefatos por deal no SQLite e mantém no servidor a ACL Chinese Wall, o isolamento de credenciais e a linhagem por célula.

## Superfície

- Streamable HTTP em `127.0.0.1:8765`
- Identidade de produção: JWT OIDC (`GOV_OIDC_JWKS_URI` ou `GOV_OIDC_PUBLIC_KEY`, `GOV_OIDC_ISSUER`, `GOV_OIDC_AUDIENCE`)
- Tokens bearer de demonstração somente com `GOV_DEMO=1` (testes e agentes persona)
- Blueprints: `financial_spread`, `trading_comps`, `debt_maturity`
- Ferramentas: `list_deals`, `create_artifact`, `open_artifact_version`, `upsert_artifact_cells`, `compute_derived_cells`, `get_artifact`, `get_cell_lineage`, `publish_artifact_version`, `query_audit_log`, `grant_deal_membership`, `revoke_deal_membership`, `request_wall_cross`, `approve_wall_cross`, `query_published_analytics`

Os resultados JSON das ferramentas são a superfície do produto. Um cockpit pode consumi-los depois sem alterar o ledger.

## Instalação

```powershell
uv sync --extra dev --extra analytics
$env:GOV_SECRET_DATAROOM = "local-dataroom-secret"
```

### OAuth de produção em loopback

Não commite segredos do IdP nem tokens. Nesta estação o IdP é o emissor local em `127.0.0.1:8788`, pinado em `ops/idp/config.json`.

```powershell
.\scripts\serve_oidc.ps1
```

Equivalente manual:

```powershell
.\.venv\Scripts\python.exe scripts\local_idp.py serve
$env:GOV_DEMO = "0"
$env:GOV_OIDC_JWKS_URI = "http://127.0.0.1:8788/jwks"
$env:GOV_OIDC_ISSUER = "http://127.0.0.1:8788"
$env:GOV_OIDC_AUDIENCE = "gov-artifact-mcp"
$env:GOV_OIDC_SSRF_SAFE = "0"
uv run gov-artifact-mcp seed
uv run gov-artifact-mcp serve
```

Os JWTs das personas ficam em `data/idp/tokens.json`. Copie o da persona ativa para `GOV_MCP_DEV_TOKEN`. O `sub` do JWT (ou `GOV_OIDC_PRINCIPAL_CLAIM`) mapeia para `principals.principal_id`. Principais desconhecidos ou desabilitados falham fechado. O bind permanece em `127.0.0.1` com proteção de host/origem.

Callbacks de Desktop: `http://localhost:8787/callback` e `https://www.cursor.com/agents/mcp/oauth/callback`.

### Tokens locais de demonstração

```powershell
$env:GOV_DEMO = "1"
uv run gov-artifact-mcp seed
uv run gov-artifact-mcp serve
```

| Persona | Token |
| --- | --- |
| analyst_A | `demo-analyst-a-token` |
| analyst_B | `demo-analyst-b-token` |
| md | `demo-md-token` |
| compliance | `demo-compliance-token` |

Substitua com `GOV_TOKEN_ANALYST_A`, `GOV_TOKEN_ANALYST_B`, `GOV_TOKEN_MD`, `GOV_TOKEN_COMPLIANCE`. Tokens de demonstração não são autenticação de produção.

## Snapshots

A fonte padrão de mercado é o fixture sintético no formato CVM.

| Variável | Função |
| --- | --- |
| `GOV_MARKET_SOURCE=fixture` | Fixture offline padrão do spread |
| `GOV_MARKET_SOURCE=snapshot` | Interpreta um ZIP DFP da CVM local (`GOV_CVM_SNAPSHOT`; nesta estação o dump 2024 já está em `F:\Archive\Dev\python\DecifraCR\data\raw\dfp\dfp_cia_aberta_2024.zip`) |
| `GOV_MARKET_SOURCE=live` | Busca somente `dados.cvm.gov.br`; grava o ZIP SHA-256 em `data/cvm_snapshots/` |
| `GOV_PRICE_SNAPSHOT` | JSON de preços depositado pelo operador para `trading_comps` |
| `GOV_SGS_SNAPSHOT` | JSON SGS do BCB depositado pelo operador para `debt_maturity` |
| `GOV_INDEXER_SOURCE=live` | Busca séries SGS em `api.bcb.gov.br` para `data/sgs_snapshots/` |
| `GOV_DATA_DIR` | Substitui o diretório de snapshots, Parquet e pacotes de linhagem |

O modelo nunca informa URL nem credencial. Buscas ao vivo usam lista de hosts permitidos.

## Fluxo de publicação

1. Um editor cria um rascunho em um deal do qual participa.
2. O editor chama `publish_artifact_version` e a versão passa a `pending_review`.
3. Um `md` distinto chama a mesma ferramenta e publica. Quem submeteu não pode aprovar o próprio ticket.
4. Versões publicadas permanecem imutáveis. Um restatement usa `open_artifact_version`.

## Agentes persona

Com o servidor em execução (`GOV_DEMO=1`):

```powershell
python -m uv run python agents/run_personas.py
```

## Gerações de agentes testadores

Os agentes testadores da geração 0 sobem um servidor demo em loopback, executam um agente roteirizado por controle exigido e gravam `agents/logs/generation-0/uses.md` com intenção, plano, execução e resultado.

```powershell
.venv\Scripts\python.exe -m agents.tester run --generation 0
.venv\Scripts\python.exe -m agents.tester improve --generation 0
.venv\Scripts\python.exe -m agents.tester next --from 0
```

`improve` grava `agents/improvements/generation-0.md`. `next` copia os agentes anteriores, acrescenta os testes nomeados no parecer e grava `agents/generations/1/manifest.json`. Para um único agente: `--agent g0-chinese-wall`.

## Mission harness

O user goal esta em `ops/mission/goal.json`. O orquestrador despacha times, grava memoria em `ops/mission/memory.json` e exige um AAR por tarefa em `docs/aar/`.

```powershell
.\.venv\Scripts\python.exe -m agents.orchestrator status
.\.venv\Scripts\python.exe -m agents.orchestrator loop --max-loops 2
```

## Testes

```powershell
uv sync --extra dev --extra analytics
uv run pytest -q
```

Os testes são offline. Adaptadores ao vivo são comprovados com snapshots gravados.

Veja `AGENTS.md`, `PLAN.md`, `docs/adr/0001-v01-scope.md`, `docs/adr/0002-oauth-loopback.md`, `docs/threat-model.md` e `docs/sdlc-workflow.md`.

## Fora de escopo

UI de cockpit, MCP Apps / `ui://`, bind em rede compartilhada, Docker como requisito, Cedar/OpenFGA/OpenBao, runtime OpenLineage.
