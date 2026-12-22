# Orchestrator

Missao: cumprir UG-001 em `ops/mission/goal.json`.

O orquestrador:

1. Le `catalog.json` (tools MCP, SDLC, fontes locais e externas).
2. Le e grava `ops/mission/memory.json`.
3. Despacha pacotes em `ops/mission/waves/`.
4. Entrega cada pacote a um time independente.
5. Exige um AAR em `docs/aar/<task>/` antes de marcar progresso.

Comandos:

```powershell
.\.venv\Scripts\python.exe -m agents.orchestrator status
.\.venv\Scripts\python.exe -m agents.orchestrator dispatch
.\.venv\Scripts\python.exe -m agents.orchestrator loop --max-loops 2
```

O harness nao chama modelo. Times nao escrevem `roadmap.json`.
