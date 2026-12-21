# Plan: Admin de membership e wall-cross

- Status: draft
- Spec: `intent/007-wall-cross/spec.md`

## Arquivos que mudam

- `src/gov_artifact_mcp/acl.py`
- `src/gov_artifact_mcp/service.py`
- `tests/test_wall_cross.py`

## Ordem de trabalho

1. Honrar `valid_to` nas checagens de membership.
2. Acrescentar ferramentas MD de grant/revoke.
3. Acrescentar tickets de wall-cross.

## Riscos

- Tratar wall-cross como bypass de ACL sem expiração.

## Prova

- `make lint`
- `make test`

## Divisão de worktree paralelo

Faixa ACL: `acl.py`.
