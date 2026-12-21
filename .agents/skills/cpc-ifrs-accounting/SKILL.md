---
name: cpc-ifrs-accounting
description: Aplica matemática Decimal só CPC/IFRS brasileira, escala CVM, CON vs IND, identidade do balanço e 0 vs null vs N/A. Use ao editar financial_spread, money, calc, fixtures CVM, restatements ou células derivadas.
---

# Contabilidade CPC/IFRS

Dono da política: [dono de política nomeado]

Esta skill é **consultiva**. A aplicação determinística está em hooks, testes e código do servidor. O Grok Build não aplica o campo `allowed-tools` do Claude dentro de skills.

## Regras

- Valores entram como string e persistem como TEXT Decimal. Rejeite `float`.
- `VL_CONTA` da CVM é escalado por `ESCALA_MOEDA` (`MIL` → ×1000, `UNIDADE` → ×1). Veja `money.scale_factor`.
- `CON` (consolidado) vs `IND` (individual) são filings distintos. Não os misture numa versão.
- Acompanhe restatement e versão. Não sobrescreva versão publicada; crie um rascunho novo.
- Pine `as_of_date`. FX/PTAX fica fora. Preços de mercado alimentam `trading_comps` só via snapshot hasheado.
- Identidade de balanço em `spread.balance_ok`: `|Ativo - (Passivo circulante + Passivo não circulante + PL)| <= 0.01`, isto é, contas `1` vs `2.01+2.02+2.03`.
- Distinga `0` (zero presente), `null` (valor ausente) e N/A / presence não aplicável. Não coerce N/A para zero.
- Indexadores brasileiros de dívida (CDI, IPCA, SELIC, TR) pertencem a `debt_maturity`. Não invente matemática de indexador no spread.
- Células derivadas usam a AST em lista branca (`+ - * /` e refs de célula). Sem `eval` / `exec`.

## Não faça

- Usar ponto flutuante binário para dinheiro, margens ou checagens de balanço
- Tratar conta ausente como zero salvo presence explícita `ZERO`
- Mudar escala do fixture ou CON/IND sem atualizar linhagem e testes
