## Summary
<!-- Briefly describe what this Pull Request changes and why -->

## Linked Issue
Closes #

## Verification Checklist
- [ ] `python -m ruff check app tests migrations scripts` passes with 0 errors
- [ ] `python -m pytest -v` passes with all tests green
- [ ] `docker compose config -q` validates cleanly (if Compose/infra files changed)
- [ ] No secrets, `.env`, `infra/env/`, or `node_modules/` committed
