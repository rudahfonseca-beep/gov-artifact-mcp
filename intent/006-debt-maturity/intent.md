# Intent: debt_maturity

- Status: signed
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
- Fatia assinada pelo operador.

## Perguntas em aberto

- Convenções de contagem de dias para cascatas futuras de fluxo de caixa.
