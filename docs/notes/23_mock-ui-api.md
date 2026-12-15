# Mock UI and backend API

- **Date:** 2026-12-12 21:55
- **Commit:** `41ea6b8`, `222358f` (merged in PR #4, `7f62247`)
- **Author:** Visnuka

## What
- `server/app/`: FastAPI backend (`api`, `schemas`, `services`, `database`) with an estimate endpoint; tests in `server/tests/test_api.py`.
- `web/src/`: Vue mock UI — property form, borey picker, district map/grid, estimate card, result panel. `api.ts` moved into `web/src/api/`.

## Open
- The server still serves the NN (`models/neural_network/filtered`), not the GB champion.

## Files
- `server/app/`, `server/tests/`, `web/src/`
