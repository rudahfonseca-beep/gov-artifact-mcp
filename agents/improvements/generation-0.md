# Parecer de melhoria da geração 0

- Resultado: 15/15 agentes passaram
- Falhas: nenhuma

## Experiência

- `g0-unauthenticated`: Falhas sem autenticação são ruidosas; mantenha-as distintas de ARTIFACT_OR_DEAL_NOT_FOUND.
- `g0-membership`: Grant/revoke de membership aparece no próximo list_deals; mantenha esse contrato de latência.
- `g0-wall-cross`: A expiração de wall-cross exigiu um relógio de harness no SQLite; a superfície MCP não tem controle de tempo para testadores.

## Propostas de produto

- (experience) `g0-unauthenticated`: Falhas sem autenticação são ruidosas; mantenha-as distintas de ARTIFACT_OR_DEAL_NOT_FOUND.
- (experience) `g0-membership`: Grant/revoke de membership aparece no próximo list_deals; mantenha esse contrato de latência.
- (experience) `g0-wall-cross`: A expiração de wall-cross exigiu um relógio de harness no SQLite; a superfície MCP não tem controle de tempo para testadores.

## Próxima geração

- `g1-oauth-jwt`: A geração 0 rodou em modo GOV_DEMO. Acrescentar um testador JWT quando houver fixture de IdP.
- `g1-persona-covers-new-tools`: O script persona original ainda cobre só ferramentas da v0.1. A geração 1 deve manter comps, debt, wall-cross e analytics no catálogo de testadores.
- `g1-replay-generation-0`: Manter cada agente da geração anterior como testador de regressão.
