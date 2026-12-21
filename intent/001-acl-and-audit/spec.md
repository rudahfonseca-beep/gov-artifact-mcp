# Spec: ACL, vault e auditoria em cadeia de hashes

- Status: draft
- Intent: `intent/001-acl-and-audit/intent.md`
- Versões de prompt/skill usadas: `chinese-wall-security`, `mcp-2026-compliance`, `AGENTS.md`

## Requisitos

1. A autorização usa membership no deal gravado no artefato, na versão ou na célula. O `deal_id` do cliente é só uma dica.
2. Ids entre deals e ids ausentes compartilham `ARTIFACT_OR_DEAL_NOT_FOUND`.
3. Schemas de ferramenta omitem `user_id`, `role` e `created_by`. A identidade vem do bearer token.
4. Segredos carregam de `GOV_SECRET_*` (e env relacionado). Args de ferramenta nunca carregam credencial bruta.
5. Payloads de sucesso e strings de erro são scrubbed para formas bruta, URL-encoded e Base64 do segredo.
6. `audit_events` é append-only. A cadeia de hashes usa SHA-256 e `BEGIN IMMEDIATE`. Git e OTel não substituem este log.
7. Compliance vê só metadados de auditoria hasheados.

## Desenho

Implementado na v0.1 hoje:

- `PythonPolicy` + histórico de `deal_memberships` (`valid_from` / `valid_to`)
- `EnvVault` + `scrub` / `scrub_text` (os docs chamam isto de `OutputScrubber`)
- Cadeia de hashes `audit.append_event` e triggers de imutabilidade SQLite
- Publicação four-eyes: submit do analista → `pending_review`; `md` distinto publica

Lacunas restantes (não nesta passagem SDLC):

- `cacheScope` MCP explícito em resultados por deal
- Tratamento completo de mismatch de header MCP `2026-07-28` (`400` / `-32020`)
- IdP de produção no lugar de `StaticTokenVerifier`

## Preocupações sinalizadas / conflitos de política

- Tokens de demonstração são segredos copiáveis. Quem tem o token é aquela persona.
- O scrubber não redige um segredo que o processo nunca carregou, nem um segredo partido entre campos.
- `~/.grok/mcp_credentials.json` é texto local com `0600` só do dono no Unix.
