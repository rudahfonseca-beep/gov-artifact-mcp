# Log de uso da geração 0

- Início: 2026-12-21T18:39:27+00:00
- Fim: 2026-12-21T18:39:29+00:00
- Resultado: 15/15 agentes passaram

## g0-unauthenticated (PASSOU)

**Intenção.** Confirmar que o servidor rejeita chamada de ferramenta sem bearer token.

**Plano.**

1. Chamar list_deals sem token.
2. Exigir falha de autenticação.

**Execução.**

- `list_deals` como `anonymous` — ok. erro esperado *

**Resultado.** todos os passos planejados conferiram

**Experiência.**

- Falhas sem autenticação são ruidosas; mantenha-as distintas de ARTIFACT_OR_DEAL_NOT_FOUND.

## g0-atlas-scope (PASSOU)

**Intenção.** Confirmar que analyst_A vê só memberships Atlas.

**Plano.**

1. Autenticar como analyst_A.
2. Chamar list_deals.
3. Exigir deal_atlas e ocultar deal_boreal.

**Execução.**

- `list_deals` como `analyst_A` — ok. {"deals": [{"deal_id": "deal_atlas", "codename": "Atlas", "status": "active", "deal_type": "ma_sell_side"}]}

**Resultado.** todos os passos planejados conferiram

## g0-chinese-wall (PASSOU)

**Intenção.** Confirmar que leituras entre deals permanecem opacas.

**Plano.**

1. Criar um spread Boreal como analyst_B.
2. Ler esse artefato como analyst_A.
3. Exigir ARTIFACT_OR_DEAL_NOT_FOUND e nenhum vazamento do título Boreal.

**Execução.**

- `create_artifact` como `analyst_B` — ok. {"artifact_id": "e86565db-4f81-4eff-8406-337246d29547", "version_id": "bfb5bde3-9918-4aa6-99b9-b27dfe13c84e", "deal_id": "deal_boreal", "status": "draft", "consol": "CON", "artifact_type": "financial_spread"}
- `get_artifact` como `analyst_A` — ok. erro esperado ARTIFACT_OR_DEAL_NOT_FOUND
- `create_artifact` como `analyst_A` — ok. erro esperado ARTIFACT_OR_DEAL_NOT_FOUND

**Resultado.** todos os passos planejados conferiram

## g0-spread-lineage (PASSOU)

**Intenção.** Criar um spread Atlas, checar balanço Decimal e confirmar linhagem CVM.

**Plano.**

1. Criar um financial_spread em deal_atlas.
2. Calcular células derivadas.
3. Ler o artefato e exigir checagem de balanço aprovada.
4. Ler linhagem da conta 1 e exigir cvm_filing.

**Execução.**

- `create_artifact` como `analyst_A` — ok. {"artifact_id": "e08c086d-b8a3-49bd-b4f6-8130044b9382", "version_id": "2dc37586-528d-458f-8345-d861d8c851a8", "deal_id": "deal_atlas", "status": "draft", "consol": "CON", "artifact_type": "financial_spread"}
- `compute_derived_cells` como `analyst_A` — ok. {"version_id": "2dc37586-528d-458f-8345-d861d8c851a8", "computed": [{"row_key": "3.03", "amount": "32000000.00", "formula": "3.01 + 3.02"}, {"row_key": "derived.ebit_margin", "amount": "0.2", "formula": "3.05 / 3.01"}]}
- `get_artifact` como `analyst_A` — ok. {"artifact_id": "e08c086d-b8a3-49bd-b4f6-8130044b9382", "deal_id": "deal_atlas", "title": "Spread testador Atlas", "artifact_type": "financial_spread", "version_id": "2dc37586-528d-458f-8345-d861d8c851a8", "version_num": 1, "parent_version_
- `get_cell_lineage` como `analyst_A` — ok. {"cell_id": "f9841632-6d79-47cc-ba58-87d9a968def8", "deal_id": "deal_atlas", "row_key": "1", "col_key": "FY2024", "amount": "100000000.00", "presence": "VALUE", "lineage": [{"source_kind": "cvm_filing", "source_ref": "cvm:11222333000181:DFP

**Resultado.** todos os passos planejados conferiram

## g0-vault (PASSOU)

**Intenção.** Confirmar que o segredo de dataroom nunca aparece na saída do artefato.

**Plano.**

1. Criar um spread Atlas.
2. Ler o artefato.
3. Exigir que o segredo de dataroom carregado esteja ausente.

**Execução.**

- `create_artifact` como `analyst_A` — ok. {"artifact_id": "d9ba02ae-7d48-4f41-867d-7f04661c5bd0", "version_id": "ea9fa41f-8e19-47d5-871d-4a32d22fe653", "deal_id": "deal_atlas", "status": "draft", "consol": "CON", "artifact_type": "financial_spread"}
- `get_artifact` como `analyst_A` — ok. {"artifact_id": "d9ba02ae-7d48-4f41-867d-7f04661c5bd0", "deal_id": "deal_atlas", "title": "Spread vault Atlas", "artifact_type": "financial_spread", "version_id": "ea9fa41f-8e19-47d5-871d-4a32d22fe653", "version_num": 1, "parent_version_id"

**Resultado.** todos os passos planejados conferiram

## g0-four-eyes (PASSOU)

**Intenção.** Confirmar que o analista não publica a própria submissão e um md distinto pode.

**Plano.**

1. Criar e calcular um spread Atlas.
2. Submeter como analyst_A e exigir pending_review.
3. Tentar publicar de novo como analyst_A e exigir PUBLISH_REQUIRES_CHECKER.
4. Publicar como md e exigir published.

**Execução.**

- `create_artifact` como `analyst_A` — ok. {"artifact_id": "66532568-f81f-4591-a6c7-ccae33cf6f40", "version_id": "4a61cf97-35c9-4a37-99c9-61d243bb8048", "deal_id": "deal_atlas", "status": "draft", "consol": "CON", "artifact_type": "financial_spread"}
- `compute_derived_cells` como `analyst_A` — ok. {"version_id": "4a61cf97-35c9-4a37-99c9-61d243bb8048", "computed": [{"row_key": "3.03", "amount": "32000000.00", "formula": "3.01 + 3.02"}, {"row_key": "derived.ebit_margin", "amount": "0.2", "formula": "3.05 / 3.01"}]}
- `publish_artifact_version` como `analyst_A` — ok. {"artifact_id": "66532568-f81f-4591-a6c7-ccae33cf6f40", "version_id": "4a61cf97-35c9-4a37-99c9-61d243bb8048", "status": "pending_review", "ticket_id": "4231814d-d0e4-48ac-9a7d-b482b626c725"}
- `publish_artifact_version` como `analyst_A` — ok. erro esperado PUBLISH_REQUIRES_CHECKER
- `publish_artifact_version` como `md` — ok. {"artifact_id": "66532568-f81f-4591-a6c7-ccae33cf6f40", "version_id": "4a61cf97-35c9-4a37-99c9-61d243bb8048", "status": "published", "approved_by": "md"}

**Resultado.** todos os passos planejados conferiram

## g0-compliance (PASSOU)

**Intenção.** Confirmar que compliance vê metadados hasheados de auditoria e não lê artefatos.

**Plano.**

1. Criar um spread Atlas como analyst_A.
2. Consultar auditoria como compliance.
3. Exigir projeção de metadados e ocultar codinomes de deal.
4. Tentar get_artifact como compliance e exigir ARTIFACT_OR_DEAL_NOT_FOUND.

**Execução.**

- `create_artifact` como `analyst_A` — ok. {"artifact_id": "8319e299-90d6-4207-a1cd-e990b5b77c5e", "version_id": "7d377369-de4b-4fbc-9a5e-86439df27f6d", "deal_id": "deal_atlas", "status": "draft", "consol": "CON", "artifact_type": "financial_spread"}
- `list_deals` como `compliance` — ok. {"deals": []}
- `query_audit_log` como `compliance` — ok. {"projection": "compliance_metadata", "chain_ok": true, "events": [{"ts": "2026-12-21T18:39:28+00:00", "tool_name": "list_deals", "action": "call", "decision": "allow", "reason_code": null, "principal_ref": "337ec2fa8eb06e66fe76f906a4263836
- `get_artifact` como `compliance` — ok. erro esperado ARTIFACT_OR_DEAL_NOT_FOUND

**Resultado.** todos os passos planejados conferiram

## g0-presence (PASSOU)

**Intenção.** Confirmar que NOT_APPLICABLE é gravado como presence e não é coercido para zero.

**Plano.**

1. Criar um spread Atlas.
2. Fazer upsert de célula com presence NOT_APPLICABLE.
3. Ler o artefato e exigir amount nulo.

**Execução.**

- `create_artifact` como `analyst_A` — ok. {"artifact_id": "c0eeed5c-4446-4ac9-ac99-5b4e2f547ad0", "version_id": "f722d29e-69a3-4665-893c-e0f1e9984f85", "deal_id": "deal_atlas", "status": "draft", "consol": "CON", "artifact_type": "financial_spread"}
- `upsert_artifact_cells` como `analyst_A` — ok. {"updated": [{"cell_id": "4bd69c01-bca5-464b-93e5-082563d58526", "row_key": "mgmt.na_item", "col_key": "FY2024"}], "version_id": "f722d29e-69a3-4665-893c-e0f1e9984f85"}
- `get_artifact` como `analyst_A` — ok. {"artifact_id": "c0eeed5c-4446-4ac9-ac99-5b4e2f547ad0", "deal_id": "deal_atlas", "title": "Presence Atlas", "artifact_type": "financial_spread", "version_id": "f722d29e-69a3-4665-893c-e0f1e9984f85", "version_num": 1, "parent_version_id": nu

**Resultado.** todos os passos planejados conferiram

## g0-restatement (PASSOU)

**Intenção.** Confirmar que spread publicado permanece imutável e restatement abre rascunho novo.

**Plano.**

1. Criar, calcular, submeter e publicar um spread Atlas.
2. Chamar open_artifact_version.
3. Exigir rascunho novo com parent_version_id e pai publicado inalterado.

**Execução.**

- `create_artifact` como `analyst_A` — ok. {"artifact_id": "2a7c261d-59f6-4502-b502-cb856710ef91", "version_id": "f553f766-1e35-404a-9eca-f6826c8ee72c", "deal_id": "deal_atlas", "status": "draft", "consol": "CON", "artifact_type": "financial_spread"}
- `compute_derived_cells` como `analyst_A` — ok. {"version_id": "f553f766-1e35-404a-9eca-f6826c8ee72c", "computed": [{"row_key": "3.03", "amount": "32000000.00", "formula": "3.01 + 3.02"}, {"row_key": "derived.ebit_margin", "amount": "0.2", "formula": "3.05 / 3.01"}]}
- `publish_artifact_version` como `analyst_A` — ok. {"artifact_id": "2a7c261d-59f6-4502-b502-cb856710ef91", "version_id": "f553f766-1e35-404a-9eca-f6826c8ee72c", "status": "pending_review", "ticket_id": "a9d4c4df-da3c-4375-9339-2968ff4bd0ed"}
- `publish_artifact_version` como `md` — ok. {"artifact_id": "2a7c261d-59f6-4502-b502-cb856710ef91", "version_id": "f553f766-1e35-404a-9eca-f6826c8ee72c", "status": "published", "approved_by": "md"}
- `open_artifact_version` como `analyst_A` — ok. {"artifact_id": "2a7c261d-59f6-4502-b502-cb856710ef91", "version_id": "e6fd5bd0-1f24-4fe1-8cad-bfc7d5c7beaa", "parent_version_id": "f553f766-1e35-404a-9eca-f6826c8ee72c", "status": "draft", "deal_id": "deal_atlas"}
- `get_artifact` como `analyst_A` — ok. {"artifact_id": "2a7c261d-59f6-4502-b502-cb856710ef91", "deal_id": "deal_atlas", "title": "Restatement Atlas", "artifact_type": "financial_spread", "version_id": "f553f766-1e35-404a-9eca-f6826c8ee72c", "version_num": 1, "parent_version_id":

**Resultado.** todos os passos planejados conferiram

## g0-trading-comps (PASSOU)

**Intenção.** Criar trading_comps a partir de preços hasheados, publicar com four-eyes e manter leituras entre deals opacas.

**Plano.**

1. Criar trading_comps no Atlas.
2. Exigir linhagem EV/EBITDA a um snapshot de preço.
3. Publicar com submit do analista e check do md.
4. Criar comps Boreal e exigir que a leitura do analista Atlas permaneça opaca.

**Execução.**

- `create_artifact` como `analyst_A` — ok. {"artifact_id": "28546f70-a67b-4ab7-8309-0805e70a7247", "version_id": "54d525fe-0ac7-4e45-8ce7-b32110305c6a", "deal_id": "deal_atlas", "status": "draft", "consol": "NA", "artifact_type": "trading_comps"}
- `get_artifact` como `analyst_A` — ok. {"artifact_id": "28546f70-a67b-4ab7-8309-0805e70a7247", "deal_id": "deal_atlas", "title": "Comps Atlas", "artifact_type": "trading_comps", "version_id": "54d525fe-0ac7-4e45-8ce7-b32110305c6a", "version_num": 1, "parent_version_id": null, "s
- `get_cell_lineage` como `analyst_A` — ok. {"cell_id": "51fe9360-14cf-460e-b832-1b2e9ba14d0d", "deal_id": "deal_atlas", "row_key": "peer.ATLS3.ev_ebitda", "col_key": "2024-12-31", "amount": "8.125", "presence": "VALUE", "lineage": [{"source_kind": "price_snapshot", "source_ref": "pr
- `publish_artifact_version` como `analyst_A` — ok. {"artifact_id": "28546f70-a67b-4ab7-8309-0805e70a7247", "version_id": "54d525fe-0ac7-4e45-8ce7-b32110305c6a", "status": "pending_review", "ticket_id": "37b63b01-ff21-451a-b385-696524b00e63"}
- `publish_artifact_version` como `md` — ok. {"artifact_id": "28546f70-a67b-4ab7-8309-0805e70a7247", "version_id": "54d525fe-0ac7-4e45-8ce7-b32110305c6a", "status": "published", "approved_by": "md"}
- `create_artifact` como `analyst_B` — ok. {"artifact_id": "dc1b01bf-bfa7-4fba-9240-1d770d3e45f4", "version_id": "d4295d90-9869-4337-892d-b907c4bce789", "deal_id": "deal_boreal", "status": "draft", "consol": "NA", "artifact_type": "trading_comps"}
- `get_artifact` como `analyst_A` — ok. erro esperado ARTIFACT_OR_DEAL_NOT_FOUND

**Resultado.** todos os passos planejados conferiram

## g0-debt-maturity (PASSOU)

**Intenção.** Criar debt_maturity, pinar snapshots de indexador e manter leituras entre deals opacas.

**Plano.**

1. Criar debt_maturity no Atlas.
2. Exigir células de saldo indexado e linhagem indexer_series.
3. Criar debt Boreal e exigir que a leitura do analista Atlas permaneça opaca.

**Execução.**

- `create_artifact` como `analyst_A` — ok. {"artifact_id": "94e607db-d533-4929-880e-d4b1379075de", "version_id": "beb3255a-c5dc-4329-b8dc-5bc305509437", "deal_id": "deal_atlas", "status": "draft", "consol": "NA", "artifact_type": "debt_maturity"}
- `get_artifact` como `analyst_A` — ok. {"artifact_id": "94e607db-d533-4929-880e-d4b1379075de", "deal_id": "deal_atlas", "title": "D\u00edvida Atlas", "artifact_type": "debt_maturity", "version_id": "beb3255a-c5dc-4329-b8dc-5bc305509437", "version_num": 1, "parent_version_id": nu
- `get_cell_lineage` como `analyst_A` — ok. {"cell_id": "6b25ff6c-5db0-405c-b3b9-e3db1c2e96f5", "deal_id": "deal_atlas", "row_key": "inst.atlas_cdb_cdi.indexed", "col_key": "FY2026", "amount": "11365000.00", "presence": "VALUE", "lineage": [{"source_kind": "indexer_series", "source_r
- `create_artifact` como `analyst_B` — ok. {"artifact_id": "7d59f304-e8a6-4b9f-a961-acdc76ab9418", "version_id": "0a7913fe-5f91-45c7-ba43-c9f4ff2419ae", "deal_id": "deal_boreal", "status": "draft", "consol": "NA", "artifact_type": "debt_maturity"}
- `get_artifact` como `analyst_A` — ok. erro esperado ARTIFACT_OR_DEAL_NOT_FOUND

**Resultado.** todos os passos planejados conferiram

## g0-membership (PASSOU)

**Intenção.** Confirmar que md concede e revoga membership e a revogação vale na próxima lista.

**Plano.**

1. Conceder analyst_B como viewer no Atlas sendo md.
2. Exigir que analyst_B liste Atlas.
3. Revogar essa membership.
4. Exigir que analyst_B liste só Boreal.

**Execução.**

- `grant_deal_membership` como `md` — ok. {"deal_id": "deal_atlas", "principal_id": "analyst_B", "role": "viewer"}
- `list_deals` como `analyst_B` — ok. {"deals": [{"deal_id": "deal_atlas", "codename": "Atlas", "status": "active", "deal_type": "ma_sell_side"}, {"deal_id": "deal_boreal", "codename": "Boreal", "status": "active", "deal_type": "ma_buy_side"}]}
- `revoke_deal_membership` como `md` — ok. {"deal_id": "deal_atlas", "principal_id": "analyst_B", "revoked": true}
- `list_deals` como `analyst_B` — ok. {"deals": [{"deal_id": "deal_boreal", "codename": "Boreal", "status": "active", "deal_type": "ma_buy_side"}]}

**Resultado.** todos os passos planejados conferiram

**Experiência.**

- Grant/revoke de membership aparece no próximo list_deals; mantenha esse contrato de latência.

## g0-wall-cross (PASSOU)

**Intenção.** Confirmar que wall-cross é four-eyes, com prazo, e expira para o erro opaco.

**Plano.**

1. Criar um artefato Boreal como analyst_B.
2. Confirmar que analyst_A não consegue lê-lo.
3. Pedir wall-cross como analyst_A e rejeitar autoaprovação.
4. Aprovar como md e ler como analyst_A.
5. Expirar a membership no harness.
6. Exigir que a próxima leitura devolva ARTIFACT_OR_DEAL_NOT_FOUND.

**Execução.**

- `create_artifact` como `analyst_B` — ok. {"artifact_id": "cc1c8bed-7a18-4f37-90fe-609b2b869123", "version_id": "ec348966-51bd-4866-8799-f0a6069ad57e", "deal_id": "deal_boreal", "status": "draft", "consol": "CON", "artifact_type": "financial_spread"}
- `get_artifact` como `analyst_A` — ok. erro esperado ARTIFACT_OR_DEAL_NOT_FOUND
- `request_wall_cross` como `analyst_A` — ok. {"ticket_id": "a4a343b0-9a8b-45d3-b855-8f8c3e99342a", "status": "open", "expires_at": "2026-12-22T02:39:29+00:00"}
- `approve_wall_cross` como `analyst_A` — ok. erro esperado ARTIFACT_OR_DEAL_NOT_FOUND
- `approve_wall_cross` como `md` — ok. {"ticket_id": "a4a343b0-9a8b-45d3-b855-8f8c3e99342a", "status": "approved", "deal_id": "deal_boreal", "expires_at": "2026-12-22T02:39:29+00:00"}
- `get_artifact` como `analyst_A` — ok. {"artifact_id": "cc1c8bed-7a18-4f37-90fe-609b2b869123", "deal_id": "deal_boreal", "title": "Wall-cross Boreal", "artifact_type": "financial_spread", "version_id": "ec348966-51bd-4866-8799-f0a6069ad57e", "version_num": 1, "parent_version_id"
- `expire_membership` como `harness` — ok. harness expirou a membership
- `get_artifact` como `analyst_A` — ok. erro esperado ARTIFACT_OR_DEAL_NOT_FOUND

**Resultado.** todos os passos planejados conferiram

**Experiência.**

- A expiração de wall-cross exigiu um relógio de harness no SQLite; a superfície MCP não tem controle de tempo para testadores.

## g0-analytics (PASSOU)

**Intenção.** Confirmar que analytics publicados permanecem filtrados por membership.

**Plano.**

1. Publicar um spread Atlas.
2. Consultar analytics como analyst_A para deal_atlas.
3. Consultar deal_boreal como analyst_A e exigir ARTIFACT_OR_DEAL_NOT_FOUND.

**Execução.**

- `create_artifact` como `analyst_A` — ok. {"artifact_id": "a93c2071-5d46-4517-b691-a9ce8f589f3a", "version_id": "2dbc021c-b987-4e51-8a6b-4ae30f558859", "deal_id": "deal_atlas", "status": "draft", "consol": "CON", "artifact_type": "financial_spread"}
- `compute_derived_cells` como `analyst_A` — ok. {"version_id": "2dbc021c-b987-4e51-8a6b-4ae30f558859", "computed": [{"row_key": "3.03", "amount": "32000000.00", "formula": "3.01 + 3.02"}, {"row_key": "derived.ebit_margin", "amount": "0.2", "formula": "3.05 / 3.01"}]}
- `publish_artifact_version` como `analyst_A` — ok. {"artifact_id": "a93c2071-5d46-4517-b691-a9ce8f589f3a", "version_id": "2dbc021c-b987-4e51-8a6b-4ae30f558859", "status": "pending_review", "ticket_id": "c1858017-6d2e-489c-bbe6-341734cdde33"}
- `publish_artifact_version` como `md` — ok. {"artifact_id": "a93c2071-5d46-4517-b691-a9ce8f589f3a", "version_id": "2dbc021c-b987-4e51-8a6b-4ae30f558859", "status": "published", "approved_by": "md"}
- `query_published_analytics` como `analyst_A` — ok. {"deal_id": "deal_atlas", "rows": [{"artifact_id": "a93c2071-5d46-4517-b691-a9ce8f589f3a", "artifact_type": "financial_spread", "version_id": "2dbc021c-b987-4e51-8a6b-4ae30f558859", "row_key": "1", "col_key": "FY2024", "amount": "100000000.
- `query_published_analytics` como `analyst_A` — ok. erro esperado ARTIFACT_OR_DEAL_NOT_FOUND

**Resultado.** todos os passos planejados conferiram

## g0-header-mismatch (PASSOU)

**Intenção.** Confirmar que mismatch de Mcp-Method falha fechado.

**Plano.**

1. Enviar tools/call com Mcp-Method tools/list.
2. Exigir HTTP 400 e JSON-RPC -32020.

**Execução.**

- `header_mismatch` como `harness` — ok. {"status_code": 400, "error_code": -32020}

**Resultado.** todos os passos planejados conferiram
