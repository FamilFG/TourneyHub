# ADR-010: Defer Local ML Semantic Search (LaBSE) from MVP

- **Status:** Accepted
- **Date:** 2026-11-29
- **Scope:** Product Roadmap, `requirements.txt`, `infra/docker/Dockerfile`, `docker-compose.yml`

## Context
An exploratory proposal evaluated adding natural-language semantic search across tournaments and matches powered by a local multilingual sentence-embedding model (**LaBSE**, ~471M parameters) inside the backend container. While conceptually interesting for multilingual queries, we evaluated its operational impact against TourneyHub's MVP scope, multi-container Docker topology (`api`, `api-v2`, `worker`), CI/CD speed, and memory constraints.

## Decision
**Defer local ML semantic search (`LaBSE` / `torch` / `sentence-transformers`) out of the MVP (`v1.0`)** into a future `v1.1+` backlog item, prioritizing core reliability, React UI completion, live Docker verification, documentation, and test quality gates.

## Alternatives Considered
- **Bundle Local `LaBSE` inside `requirements.txt` & Docker Image:** Adds ~2–4 GB of PyTorch/Transformer dependencies, slows GitHub Actions CI pipelines dramatically, consumes ~1.8–2+ GB RAM per Python container (4–6+ GB across `api`, `api-v2`, and `worker`), and exceeds typical 512 MB free-tier hosting limits — all to search a dataset currently measured in dozens of tournaments.
- **External HTTP Embedding Adapter (`httpx`) behind a Feature Toggle:** Viable post-MVP option (`SEARCH_AI_ENABLED=false`) if semantic search becomes a user priority, keeping PyTorch out of backend images while relying on keyword fallback when offline.

## Consequences
- **Positive:** Prevents scope creep during final delivery, preserves lightweight fast Docker builds and CI runs, and keeps container memory footprint minimal.
- **Positive:** Leaves the architecture cleanly extensible for a future external search adapter (`v1.1`) without touching `app/domain/`.
- **Trade-off:** MVP tournament discovery relies on structured tournament listing and direct filters rather than natural-language vector similarity.
