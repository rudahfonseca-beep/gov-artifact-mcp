# Revisão

Três passagens marcadas, nesta ordem:

1. **Bugs** — correção, regressões, testes faltando
2. **Segurança** — Chinese Wall, segredos, integridade da auditoria, superfície MCP
3. **Compliance** — contra `intent/*/spec.md`, `intent/*/plan.md` e `docs/threat-model.md`

## Importante vs nit

- **Importante**: corrigir antes do merge. Segurança, MNPI, Decimal, ACL, auditoria ou desvio de spec.
- **Nit**: clareza ou estilo opcional. Teto de **5 nits por revisão**. Resuma o restante como contagem.

Exclua arquivos gerados (`dist/`, `__pycache__/`, `.venv/`) e checagens já aplicadas pelo CI (`make lint`, `make test`, `make test-hooks`).

## Separação de deveres

O agente que escreveu o código não pode aprovar o próprio PR. O merge exige aprovação humana via branch protection.

Achados repetidos voltam para [`AGENTS.md`](AGENTS.md) em **Erros comuns de agentes**.
