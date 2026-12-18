# 🐇 Cuniculture

Suivi d'élevage de lapins : lapins et photos, saillies, mises bas, engraissement, dépenses,
et tableau de bord des « 10 commandements ».

## Démarrage rapide
```bash
cp .env.example .env
make up                       # db + api + front
# front : http://localhost:5173 · API : http://localhost:8000/api/docs
```
Sans Docker : `make setup && make test`.

## Où est quoi
- `docs/ROADMAP.md` — avancement par phase · `docs/SPEC.md` — règles métier
- `docs/DATA_MODEL.md`, `docs/SECURITY.md`, `docs/AGENTS_WORKFLOW.md`, `docs/adr/`
- `AGENTS.md` — consignes communes à toutes les IA de développement
