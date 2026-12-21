# Segurança

O servidor escuta em loopback. A autenticação de produção é JWT OIDC. Tokens estáticos com `GOV_DEMO=1` servem só para testes locais. Não exponha este processo em rede compartilhada.

Reporte problemas em privado ao dono do repositório. Não anexe dados reais de deal, tokens, JWTs ou segredos de dataroom.

Limites conhecidos:

- `StaticTokenVerifier` de demonstração não é autenticação de produção.
- Principais JWT desconhecidos ou desabilitados falham fechado como `UNAUTHENTICATED`.
- A auditoria de compliance é só metadados, de propósito.
- Wall-cross é uma concessão com prazo. Leituras entre deals permanecem `ARTIFACT_OR_DEAL_NOT_FOUND`.
- O scrubber de saída redige valores `GOV_SECRET_*` carregados e encodings comuns; não é prova contra todo canal de vazamento.
- Arquivos de snapshot, Parquet e pacotes de linhagem herdam as permissões de sistema de arquivos da conta do operador.
