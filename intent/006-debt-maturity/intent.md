# Intent: debt_maturity

- Status: draft
- Owner: [dono de política nomeado]
- Slice id: 006-debt-maturity

## Problema

Trabalho de reestruturação precisa de um blueprint de vencimento de dívida com indexadores brasileiros.

## Resultado proposto

Artefatos `debt_maturity` pinam snapshots CDI/IPCA/SELIC/TR e gravam saldos indexados Decimal com linhagem.

## Usuários/sistemas afetados

- Usuários: analyst, md
- Sistemas: `debt.py`, snapshots de indexador, schema

## Restrições

- O `valor` do indexador permanece string decimal. Sem `eval`.
- A fatia permanece draft até um humano assinar.

## Perguntas em aberto

- Convenções de contagem de dias para cascatas futuras de fluxo de caixa.
