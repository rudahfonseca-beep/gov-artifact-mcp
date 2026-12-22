# Loop do time

1. Abrir `ops/mission/waves/<task_id>.json`.
2. Ler catalogo e memoria.
3. Executar somente a prova da tarefa.
4. Gravar AAR com `docs/aar/TEMPLATE.md`.
5. Se FAIL, repetir ate `--max-loops`.
6. Se BLOCKED por gate humano, parar e deixar o bloqueio no roadmap.

Times: wall, protocol, identity, ingest, comps, debt, wallcross, analytics, sdlc, signoff, ops.
