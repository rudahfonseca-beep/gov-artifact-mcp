# Intent: trading_comps

- Status: draft
- Owner: [dono de política nomeado]
- Slice id: 005-trading-comps

## Problema

O produto precisa de um blueprint de trading comps. Preços devem vir de snapshot hasheado, não de valores inventados.

## Resultado proposto

Artefatos `trading_comps` por deal com múltiplos Decimal, linhagem, Chinese Wall e publicação four-eyes.

## Usuários/sistemas afetados

- Usuários: analyst, md
- Sistemas: `comps.py`, `schema.sql`, `service.py`

## Restrições

- Sem scraping da B3. Sem preços float.
- A fatia permanece draft até um humano assinar.

## Perguntas em aberto

- Fornecedor futuro de feed de preços licenciado.
