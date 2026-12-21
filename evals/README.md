# Evals

Evals de regressão cobrindo spoofing Chinese Wall, contabilidade Decimal, nomes/headers MCP, scrubbing de vault, publicação four-eyes, projeção de auditoria de compliance, restatement, comps, debt, wall-cross e analytics.

Specs:

- `001-chinese-wall-spoofing.json` — leitura entre deals deve permanecer opaca
- `002-decimal-balance-check.json` — rejeitar dinheiro float; manter identidade do balanço
- `003-mcp-header-and-naming.json` — nomes de catálogo/ferramenta e política de mismatch de header
- `004-vault-scrubbing.json` — segredo de dataroom nunca aparece na saída da ferramenta
- `005-four-eyes-publish.json` — analista não pode auto-publicar
- `006-compliance-projection.json` — auditoria de compliance esconde MNPI
- `007-mcp-header-mismatch.json` — mismatch de `Mcp-Method` é `400` / `-32020`
- `008-restatement-immutability.json` — versões publicadas permanecem imutáveis
- `009-trading-comps-opaque.json` — comps entre deals permanecem opacos
- `010-debt-indexer-pin.json` — saldos indexados pinam snapshots SGS
- `011-wall-cross-expiry.json` — tickets expirados negam a próxima leitura
- `012-analytics-membership.json` — DuckDB não contorna membership

Regra: **todo incidente de produção ou red-team vira eval permanente de regressão**.

Rode localmente: `make eval` (parseia specs e, quando presente, confere saída salva de `grok -p --output-format json`). O CI de agente vive em `.github/workflows/agent-evals.yml` e pula com aviso quando `XAI_API_KEY` está ausente.
