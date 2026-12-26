# Rules for AI coding tools

Read [docs/architecture.md](docs/architecture.md) first.

## Honest evidence

- Runtime code never sees the simulator's true outcomes. They belong to training and evaluation.
- Never tune on the test orders. The order is train, calibrate, validate, freeze, score.
- A changed number in `results/` must come from `wrysk pipeline` or `wrysk rate-cases`, never from
  an editor.
- Call the data simulated. Claim no real savings and no causes.

## Code

- No comments and no docstrings. Use names and small functions, and explain reasons in `docs/`.
- All money goes through `domain/economics.py`.
- Claude chooses tools. Amounts, permissions and messages stay in code.
- Parse data once, at the edge, into the Pydantic models.
- Colors live only in `web/src/theme.css`. Reuse the components in `web/src/ui` and
  `web/src/charts`.
- Add a test only for a failure it would really catch.

## Before you finish

```bash
uv run ruff check && uv run ruff format --check && uv run ty check && uv run lint-imports
uv run pytest
npm --prefix web run check && npm --prefix web test && npm --prefix web run build
```

After a change to the API models, run `uv run wrysk openapi` and `npm --prefix web run prepare`.
