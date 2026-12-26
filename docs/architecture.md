# Architecture

WRYSK has two halves. The offline half simulates orders, trains the models and freezes the policy.
The online half loads those frozen files and answers requests. Nothing is trained while the app
runs.

```mermaid
flowchart TB
  subgraph offline ["wrysk pipeline"]
    direction LR
    simulate[Simulate<br/>20,000 orders] --> leaks[Check for leaks]
    leaks --> train[Train and calibrate<br/>5 models]
    train --> freeze[Freeze the policy<br/>on validation orders]
    freeze --> score[Score it on<br/>3,000 later orders]
  end
  subgraph online ["wrysk serve"]
    direction LR
    web[React web app] <--> api[FastAPI]
    api --> engine[Decision engine]
    api --> agent[Agent]
    agent --> engine
    agent <--> claude[Claude]
    agent --> services[Map, WhatsApp,<br/>payment links]
    agent --> log[(Audit log)]
  end
  offline -->|models, policy, results| online
```

## Packages

`src/wrysk/` from the outside in. A package may import only from the ones below it.

| Package | Job |
| --- | --- |
| `cli` | The commands |
| `api` | The HTTP endpoints, and the built web app |
| `integrations`, `pipeline` | Google Maps, Twilio and Razorpay with their simulated twins. The offline half, step by step |
| `agent`, `workspace` | The Claude loop, its tools, its rules and the audit log. Where files live, and the frozen fingerprint |
| `engine`, `evaluation` | Orders in, decisions out. Baselines, scores, intervals and rate cases |
| `learning` | Training, calibration, model files and leakage checks |
| `data` | The simulator, the history columns and the splits in time order |
| `domain` | Orders, options, profit formulas and the decision rule, without files or network |
| `settings`, `versions`, `canonical`, `schema` | Small shared pieces |

import-linter checks this order on every change. It also checks a second rule: `domain`, `engine`,
`agent` and `integrations` may never import `data`, because that is where the simulator keeps what
really happened.

## From order to decision

1. `domain/orders.py` checks the order. An impossible one goes to a person as `review`, with the
   names of the wrong fields.
2. `learning/models.py` predicts five chances: a cash parcel comes back, the buyer finishes the
   OTP, an OTP parcel comes back, the buyer agrees to pay online, a paid parcel fails.
3. `domain/economics.py` turns the chances into the expected profit of each option. Every option
   has the same three endings, each with its own price: the buyer drops out, the parcel is
   delivered, the parcel comes back.
4. `domain/decisions.py` takes the highest profit. On a tie, the order in `configs/policy.json`
   wins.

The decision id is a hash of the order id, its value, the chances, the costs, the chosen option and
the versions. Pricing the same order again gives the same id, and `wrysk verify` uses this to repeat
old decisions.

## The agent

Claude gets the order's value, payment method, risk and address and the buyer's reply, and decides
which tool to use next. The tools take no input, so Claude has no way to pass an amount, a phone
number or a message.

| Tool | What happens | Code refuses when |
| --- | --- | --- |
| `check_address` | Claude splits the address into parts. Code checks that the buyer really wrote each part and that the map gives the same PIN code | |
| `negotiate_prepaid` | Code sends the offer. If the buyer has already replied, Claude reads the reply as agreed, declined or unclear | the order is already paid, the return risk is below 50%, or any discount would lose money or earn less than the plan |
| `create_payment_link` | Code creates the link at the offered price | the buyer has not agreed, or the address is not verified |

Each tool works once per run, and a run ends after five calls, refused ones included.

The next step for the shop comes from the tool results, never from Claude's text. If Claude is
unavailable from the start, the planned decision stands. If the address check fails or finds a
problem, a person gets the order.

The loop and the reply reading use Claude Sonnet 5.6, and the address reading uses Claude Haiku
5.5. If a safety filter declines a Sonnet request, the API tries another Claude model.

The phone number goes neither to Claude nor into the log. The address and the reply do not go into
the log either.

## Files

| Path | What it holds | In git |
| --- | --- | --- |
| `configs/policy.json` | Costs, margins and the tie order | yes |
| `results/` | The published numbers | yes |
| `artifacts/` | Orders, true outcomes, models, the frozen policy and the audit log | no, `wrysk pipeline` makes them |
| `web/openapi.json` | The API description | yes |
| `web/src/api/` | The typed API client | no, `npm ci` makes it |

`wrysk serve` compares the policy, orders and models with the hashes stored when the policy was
frozen. If one of them changed, it stops and says so.

## Web app

`web/src/` has one folder per page (`results`, `economics`, `orders`, `agent`) and two shared ones
(`ui`, `charts`). The API client and its types are generated from `web/openapi.json`, so a field
renamed in Python breaks the TypeScript check instead of the page. The charts are plain HTML and
SVG, without a chart library, and each chart panel can be switched to a table.

## Checks

| Command | What it proves |
| --- | --- |
| `uv run ruff check`, `uv run ruff format --check` | No common mistakes, one style |
| `uv run ty check` | The types fit together |
| `uv run lint-imports` | Imports go one way, and decisions never see the answers |
| `uv run pytest` | The rules hold, and a fresh run gives the published numbers |
| `npm run check` | Style and types of the web app |
| `npm test` | The agent and order pages react correctly |

[`ci.yml`](../.github/workflows/ci.yml) runs all of them on every pull request.
