# Métricas SDLC

Mantenha três fluxos separados:

- **Git** — artefatos de engenharia (`intent/` + código)
- **OpenTelemetry** — métricas e logs de desenvolvimento/runtime do Grok Build (gates de conteúdo desligados)
- **`audit_events`** — cadeia de hashes SHA-256 no SQLite; autoridade de compliance

| Estágio | Leading | Lagging |
| --- | --- | --- |
| Plano | Fatias draft à espera de assinatura | Specs enviados sem assinatura humana |
| Desenho | Conflitos de política sinalizados em `spec.md` | Retrabalho de desenho depois do Build |
| Build | Negativas de hook (`FIX_MODE`, segredos, caminhos congelados) | Defeitos de produção por planos pulados |
| Teste | Taxa de sucesso de `make test` / `make test-hooks` | Bugs de ACL ou Decimal que escaparam |
| Deploy | Aprovações humanas de branch protection | Tentativas de publicação não autorizadas (lado servidor) |
| Manutenção | Disparos 1/2/3 sigma de `ops/bands.yaml` | Incidentes repetidos sem eval novo |

OTel não substitui `audit_events`. A reconstrução de compliance usa a cadeia SQLite.
