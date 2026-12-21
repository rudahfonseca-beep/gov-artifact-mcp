# Fluxo SDLC — gov-artifact-mcp

As regras canônicas de agente estão em [`AGENTS.md`](../AGENTS.md). Não as duplique em `CLAUDE.md`.

## Ciclo

1. **Planejar** — rascunhar ou atualizar `intent/<slice>/intent.md`, `spec.md`, `plan.md`. Assinatura humana antes do Build.
2. **Desenhar** — o spec nomeia arquivos, fronteiras de confiança e conflitos de política sinalizados.
3. **Construir** — implementar contra o plano assinado. Hooks permanecem rápidos e determinísticos. Sem hook de aprovação humana nesta fase.
4. **Testar** — `make lint`, `make test`, `make test-hooks`. Se um teste falhar, corrija o código, não o teste.
5. **Publicar** — autorização de produção/publicação é no servidor ou externa. Não gateie com substring nem `$RELEASE_APPROVAL`.
6. **Manter** — faixas de anomalia em `ops/bands.yaml`; incidentes viram casos permanentes em `evals/`; post-mortems usam `lessons/_template.md`.

## Worktrees paralelos

Worktrees precisam de um repositório git.

Depois disso, rode 2–3 fatias concorrentes em arquivos disjuntos:

```bash
grok -w acl --ref HEAD
grok -w vault --ref HEAD
grok -w spread --ref HEAD
```

Mantenha as faixas disjuntas:

| Faixa | Arquivos |
| --- | --- |
| ACL / auditoria | `src/gov_artifact_mcp/acl.py`, `auth.py`, `audit.py` |
| Segredos | `src/gov_artifact_mcp/vault.py` |
| Contabilidade | `src/gov_artifact_mcp/spread.py`, `calc.py`, `money.py` |
| Superfície MCP | `src/gov_artifact_mcp/server.py` |

Não aponte dois worktrees para `server.py` ou `schema.sql` ao mesmo tempo.

## Config nativa Grok Build

O `.grok/config.toml` do projeto contribui só `[mcp_servers]`, `[plugins]` e `[permission]`. Coloque isto em config de usuário ou gerenciada (`~/.grok/config.toml`), não no arquivo do projeto:

- opt-outs de `[compat.claude]` (`skills`, `rules`, `agents`, `mcps`, `hooks` = false) para configs `.claude/` antigas não mesclarem em silêncio num setup só Grok
- `[sandbox] profile = "gov-ma"`
- `[skills] paths = [".agents/skills"]` para o TUI carregar skills do projeto em `.agents/skills/` (o TUI varre nativamente `.grok/skills/`)

Confie nos hooks e no MCP do projeto uma vez por máquina: `/hooks-trust` ou `grok --trust`.

## MCP e credenciais

- Servidor de desenvolvimento: `http://127.0.0.1:8765/mcp` (`GOV_PORT` padrão)
- Chave do catálogo: `gov_artifact`
- Token: defina `GOV_MCP_DEV_TOKEN` no ambiente. Não o commite.
- Callbacks OAuth de Desktop opcionais: `http://localhost:8787/callback` e `https://www.cursor.com/agents/mcp/oauth/callback`
- `~/.grok/mcp_credentials.json` guarda tokens OAuth em texto local com permissão só do dono (`0600` no Unix). Prefira criptografia de disco. O perfil de sandbox `gov-ma` nega este caminho.

## Notas de sandbox

O perfil customizado `gov-ma` está em `.grok/sandbox.toml`.

- `restrict_network` bloqueia rede de processo filho só no Linux. É no-op no macOS. Chamadas de modelo/API no processo ainda têm rede.
- Perfis embutidos não protegem `~/.ssh` por padrão. A lista `deny` customizada protege.
- Linux exige `bubblewrap` quando `deny` não está vazio. Sem `bubblewrap`, a partida é recusada (fail-closed).
- O backend de sandbox no Windows não está documentado para o TUI. Confie em regras de permissão e hooks lá.

## Ponte Agents Window

`.cursor/` e `BUGBOT.md` são opcionais para Agents Window / Cloud Automations. Usuários do TUI podem ignorá-los.

Limites HTTP MCP (Agents Window na nuvem): `preToolUse` pode negar mas ignora `updated_input`; `postToolUse` recebe corpo redigido. ACL e scrubbing no servidor continuam obrigatórios.

## Skills

Skills em `.agents/skills/` são consultivas. O Grok Build não aplica o campo `allowed-tools` do Claude. A aplicação determinística está em hooks, testes e código do servidor.
