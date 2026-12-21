---
name: mcp-2026-compliance
description: Confere MCP 2026-07-28 Streamable HTTP, server/discover, headers Mcp, cacheScope, nomes de ferramenta, maker-checker e fallback ui://. Use ao editar o servidor MCP, transporte, nomes de catálogo, fluxo de publicação ou config de cliente.
---

# Compliance MCP 2026-07-28

Dono da política: [dono de política nomeado]

Esta skill é **consultiva**. A aplicação determinística está em hooks, testes e código do servidor. O Grok Build não aplica o campo `allowed-tools` do Claude dentro de skills.

## Regras

- Alvo: Streamable HTTP stateless. O servidor escuta em loopback `127.0.0.1:8765` com caminho `/mcp`.
- Suporte `server/discover` e fallback de cliente legado. Não exija sessões sticky.
- Headers `Mcp-*` que discordam do corpo JSON-RPC devem falhar fechado (`400` / `-32020`). Não aceite método ou nome divergente.
- Leituras e escritas por deal usam `cacheScope` não público (`private`). Nunca marque resultados MNPI como `public`.
- Chave do servidor no catálogo: `gov_artifact` (começa com `[A-Za-z_]`, sem `_` final). Nomes de ferramenta: só `[A-Za-z0-9_-]` — sem `.` ou `:`.
- Maker-checker é um segundo principal autenticado (`md`), não MRTR síncrono na sessão do analista.
- Se MCP Apps / `ui://` chegarem depois: defina CSP e sempre forneça fallback `content` sem UI. UI de cockpit está fora de escopo.
- Mantenha `host_origin_protection=True` e bind `127.0.0.1`.

## Não faça

- Renomear ferramentas para formas com ponto ou dois-pontos
- Colocar a porta de escuta em `0.0.0.0`
- Tratar headers de identidade fornecidos pelo cliente como autorização
