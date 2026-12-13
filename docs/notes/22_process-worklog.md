# Process doc and work log

- **Date:** 2026-11-27 23:10
- **Commit:** `d32dcf8`
- **Author:** SeaHuyty

## What
- `docs/process.md`: end-to-end steps (scrape → consolidate → clean → NN → baselines → GB → evaluate).
- `docs/notes/`: one note per commit with date, commit, what, result.

## Open
- Inference still loads the NN, and its default path `models/neural_network/model.pt` doesn't exist. Need a final GB model trained on all data and wired in.
- Option: switch from 5 random seeds to stratified 5-fold.

## Files
- `docs/process.md`, `docs/notes/`
