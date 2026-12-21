# Spec: Admin de membership e wall-cross

- Status: draft
- Intent: `intent/007-wall-cross/intent.md`
- Versões de prompt/skill usadas: `chinese-wall-security`

## Requisitos

1. Grant/revoke grava histórico de membership.
2. Wall-cross é four-eyes e com prazo.
3. Auditoria de compliance permanece só metadados.

## Desenho

`request_wall_cross` abre um ticket. `approve_wall_cross` insere membership com `valid_to`. Expiração nega a próxima leitura.

## Preocupações sinalizadas / conflitos de política

- Nomear um `deal_id` alheio real num pedido de ticket é sinal de existência; as leituras permanecem opacas.
