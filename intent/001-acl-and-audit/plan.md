# Plan: ACL, vault e auditoria em cadeia de hashes

- Status: draft
- Spec: `intent/001-acl-and-audit/spec.md`

## Arquivos que mudam

Esta passagem SDLC não altera código da aplicação. A fatia documenta o control plane existente e os gates de prova em volta dele.

- `src/gov_artifact_mcp/acl.py` — membership default-deny
- `src/gov_artifact_mcp/vault.py` — vault de env e scrubber
- `src/gov_artifact_mcp/audit.py` — cadeia de hashes
- `tests/test_acl.py`, `tests/test_scrubber.py`, `tests/test_publish_audit.py` — prova adversarial
- `schema.sql` — membership, linhagem, auditoria append-only

## Ordem de trabalho

1. Manter a ACL no servidor como único caminho de autorização.
2. Manter segredos no env do processo; nunca em prompts ou commits.
3. Manter `audit_events` como o log de compliance.
4. Acrescentar hooks/testes Grok Build para agentes não enfraquecerem `tests/` sob `FIX_MODE=1` nem gravarem segredos em arquivos rastreados.
5. Aguardar assinatura humana; não marcar esta fatia como aceita a partir de uma sessão de agente.

## Riscos

- Agente edita testes para um bugfix parecer verde — bloqueado quando `FIX_MODE=1`.
- Vazamento de linhagem entre deals via `get_cell_lineage` — deve resolver o deal a partir da célula armazenada.
- Tratar OTel ou Git como o log de auditoria — proibido.

## Prova

- `make lint`
- `make test`
- `make test-hooks`
- `analyst_A` não consegue ler um artefato Boreal; o erro é `ARTIFACT_OR_DEAL_NOT_FOUND`

## Divisão de worktree paralelo

`grok -w 001-acl` deve ficar em `acl.py` / `auth.py` / `audit.py`. Outras faixas: `vault.py`; `spread.py` / `calc.py` / `money.py`; `server.py`. Não rode dois worktrees no mesmo arquivo.
