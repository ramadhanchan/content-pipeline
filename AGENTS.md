## Agent skills

### Issue tracker

Issues and specs live as markdown files under `.scratch/<feature-slug>/`. See `docs/agents/issue-tracker.md`.

### Domain docs

Single-context: `GLOSSARY.md` + `docs/adr/` at the repo root, read lazily. See `docs/agents/domain.md`.

### Library internals

LangGraph/DeepAgents behavior that is not obvious from the API: see `docs/agents/langgraph-internals.md`.

Architecture (node map, state shape, node roles): see `.scratch/content-pipeline/spec.md`.

### Checks

Run `scripts/check.sh` before committing (ruff, mypy, pytest). The pre-commit hook calls the same script.
