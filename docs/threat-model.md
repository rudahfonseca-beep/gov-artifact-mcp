# Modelo de ameaça — gov-artifact-mcp

## Ativos

- Artefatos de deal e valores de célula (MNPI / dados confidenciais de mandato)
- Membership, tickets de wall-cross e existência do deal
- Segredos de conectores no ambiente
- Integridade da cadeia de auditoria
- Tokens OIDC e tokens bearer de demonstração
- Snapshots hasheados de CVM, preços e SGS
- Arquivos Parquet de analytics e pacotes de linhagem em disco

## Fronteira de confiança

Não confiáveis: host MCP, modelo, argumentos de ferramenta, headers Origin/Host, notas de fixture que parecem instruções, qualquer URL fornecida pelo cliente.

Confiáveis após autenticação: processo do servidor, arquivo SQLite, segredos de ambiente, snapshots depositados pelo operador.

O modelo pode pedir qualquer ferramenta com quaisquer ids. A autorização é no servidor. Buscas ao vivo usam somente hosts da allowlist (`dados.cvm.gov.br`, `api.bcb.gov.br`).

## Adversários

- Analista do mandato A tentando ler ou inferir o mandato B
- Token `compliance` roubado
- Prompt injection dentro de célula, título ou nota de linhagem
- Página local no navegador tentando DNS rebinding contra o servidor em loopback
- Eco acidental de segredo em erros de ferramenta
- Replay de membership de wall-cross expirada
- Consulta de analytics apontada aos arquivos Parquet de um deal alheio

## Controles

| Ameaça | Controle |
| --- | --- |
| IDOR entre deals | Resolver `deal_id` a partir do artefato/versão/célula armazenados. Negar com `ARTIFACT_OR_DEAL_NOT_FOUND`. |
| Oráculo em `list_deals` | Devolver só memberships ativas do principal autenticado. |
| Identidade fornecida pelo cliente | Ignorar e omitir `user_id`/`role`/`created_by` dos schemas das ferramentas. |
| Sobrescrita de membership | Linhas de histórico com `valid_from`/`valid_to`. Revogação vale no próximo pedido. |
| Wall-cross como oráculo | A concessão do ticket tem prazo e four-eyes. Não membros ainda recebem `ARTIFACT_OR_DEAL_NOT_FOUND` nas leituras. |
| Auto-publicação do analista | Submit do analista cria `pending_review`. Publicar exige `md_owner` e principal diferente de quem submeteu. MRTR não é aprovação. |
| Auditoria mutável | Triggers SQLite rejeitam `UPDATE`/`DELETE`. A cadeia de hashes usa `BEGIN IMMEDIATE`. |
| Vazamento de MNPI para compliance | Projeção reduzida: hora, ferramenta, resultado, refs hasheadas de principal/deal. Sem codinomes, títulos, notas ou valores. |
| Segredo no prompt | Ferramentas nunca aceitam credencial bruta. `EnvVault` lê o env do processo. `OutputScrubber` redige formas bruta, URL-encoded e Base64. |
| Dinheiro em float | Valores entram como string e persistem como TEXT Decimal. Contas de indexador e múltiplo usam `Decimal`. |
| Injeção de fórmula | Células derivadas usam AST em lista branca (`+ - * /` e refs de célula). Sem `eval`. |
| DNS rebinding | Bind `127.0.0.1` e `host_origin_protection=True`. |
| Adulteração publicada | Triggers bloqueiam update de versões publicadas e de suas células. Restatement abre um rascunho novo. |
| Falsificação de token | O caminho de produção verifica issuer, audience e assinatura do JWT. Principais desconhecidos ou desabilitados falham fechado. |
| SSRF via ingestão | O modelo não fornece URL. Adaptadores ao vivo fazem allowlist dos hosts CVM e BCB. |
| Vazamento de cache | FastMCP `cache_scope="private"`. Resultados de deal nunca são marcados `public`. |
| Bypass de analytics | `query_published_analytics` checa membership antes de o DuckDB ler a pasta do deal. |

## Risco residual

- Tokens estáticos de demonstração são segredos copiáveis. Quem tem o token é aquela persona.
- Bind em loopback não protege uma estação multi-usuário.
- O scrubber não redige um segredo que o processo nunca carregou, nem um segredo partido entre campos.
- Diferenças de tempo entre “ausente” e “não autorizado” são reduzidas por um erro opaco, não eliminadas.
- Permissões de SQLite, snapshot, Parquet e pacotes de linhagem são o padrão do SO da conta do operador.
- Fixtures sintéticos não substituem um extrato datado da CVM ou do SGS.
- Nomear um `deal_id` alheio real em `request_wall_cross` pode confirmar que o deal existe; as leituras permanecem opacas.
- Tokens OAuth de Desktop caem em `~/.grok/mcp_credentials.json` como texto local com permissão só do dono `0600` no Unix. Registre `http://localhost:8787/callback` e `https://www.cursor.com/agents/mcp/oauth/callback`.
- Hooks de agente e limites HTTP MCP de `.cursor/` (corpos `postToolUse` redigidos, `updated_input` ignorado) não substituem ACL nem scrubbing no servidor.
