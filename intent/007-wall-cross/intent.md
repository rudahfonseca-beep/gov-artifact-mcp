# Intent: Admin de membership e wall-cross

- Status: draft
- Owner: [dono de política nomeado]
- Slice id: 007-wall-cross

## Problema

Mudanças de membership e wall-cross com prazo existiam só no seed.

## Resultado proposto

MD pode conceder ou revogar membership. Wall-cross exige checker distinto, expira e não enfraquece erros opacos.

## Usuários/sistemas afetados

- Usuários: analyst, md, compliance
- Sistemas: `acl.py`, `service.py`, `wall_cross_tickets`

## Restrições

- Não membros ainda recebem `ARTIFACT_OR_DEAL_NOT_FOUND` nas leituras.
- A fatia permanece draft até um humano assinar.

## Perguntas em aberto

- Duração padrão de wall-cross além do default de 8 horas no pedido.
