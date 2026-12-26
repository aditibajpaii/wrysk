# WRYSK

[![CI](https://github.com/aditibajpaii/wrysk/actions/workflows/ci.yml/badge.svg)](https://github.com/aditibajpaii/wrysk/actions/workflows/ci.yml)

Many Indian shoppers pay in cash when the parcel arrives. If they refuse it, the shop pays for
shipping twice and earns nothing.

WRYSK looks at each cash-on-delivery (COD) order before it ships and picks the option with the
highest expected profit: accept cash, confirm the order with a one-time password (OTP), or ask the
buyer to pay online. An AI agent then carries the order forward. It checks the address, offers the
buyer a discount for paying online and creates the payment link. Rules in code decide what the
agent may do.

![The results page: WRYSK earns ₹269.76 per order, ₹38.17 more than cash for everyone and ₹2.99 less than a price rule without AI](docs/images/results.png)

## Result

3,000 orders from a synthetic simulator, all placed after the orders the models learned from:

| Policy | Contribution per order |
| --- | --- |
| Online payment for everyone | ₹228.02 |
| Cash for everyone | ₹231.59 |
| **WRYSK, one choice per order** | **₹269.76** |
| OTP for risky orders only | ₹271.08 |
| OTP for everyone | ₹271.90 |
| Price rule, no AI | ₹272.75 |

Contribution is the profit after shipping, fees, discounts and returns. The price rule is WRYSK's own
formula with five plain averages instead of the five models. It asks for online payment below about
₹635 and sends an OTP above that.

- WRYSK earns ₹38.17 more per order than cash for everyone (95% interval ₹21.58 to ₹53.37).
- It earns ₹2.99 less than the price rule (95% interval −₹11.08 to +₹5.08). This test cannot tell the
  two apart. Over five rebuilt worlds, scored with the simulator's true probabilities, the price rule
  leads in all five, by ₹6.84 on average.

So at these rates a simple rule is enough, and the project says so. The next table shows when that
changes.

### When the model beats the simple rules

The answer depends on five average rates. Each one is set from a published figure, then moved down
and up while the others stay put. The numbers are WRYSK's lead over the best simple rule in ₹ per
order, averaged over five simulated worlds, with the number of worlds it won.

| Average rate | Used, and source | Moved down | Moved up |
| --- | --- | --- | --- |
| Cash orders that come back | 24.2%, Meesho filing via [Voxmiro](https://voxmiro.com/cod-rto-benchmarks-india) | 22.3%: −7.78 (0 of 5) | 37.5%: −0.84 (4 of 5) |
| Buyers who finish the OTP | 93%, [OTP vendor](https://www.messagecentral.com/blog/sms-otp-ecommerce-india) | 79%: **+3.57** (5 of 5) | 98%: −4.85 (0 of 5) |
| Returns an OTP prevents | 35%, [agency](https://www.thegrowthagency.in/blogs/otp-verification-cod-rto) | 20%: −0.42 (2 of 5) | 40%: −8.23 (0 of 5) |
| Buyers who stay when cash is removed | 71%, [vendor guide](https://base.com/en-IN/blog/convert-cod-orders-to-prepaid/) | 50%: −4.57 (0 of 5) | 80%: −5.83 (0 of 5) |
| Online-paid orders that fail | 8%, [checkout vendor](https://www.1checkout.ai/post/what-is-a-prepaid-order) | 3.6%: −1.50 (1 of 5) | 9%: −4.95 (0 of 5) |

Only the Meesho figures rest on a company filing. The others are vendor or agency claims, and no
controlled test was found. The 79% and the 80% have no source, so WRYSK's one win rests on an
assumption. [Decision 8](docs/decisions.md#8-set-the-simulators-rates-from-published-figures)
explains each choice.

## How it works

```mermaid
flowchart LR
  order([Order]) --> models[5 calibrated models]
  models --> economics[Expected profit of<br/>cash, OTP and online payment]
  economics --> decision{Best option}
  decision --> agent[Claude picks the next tool]
  agent --> rules{{Rules in code}}
  rules --> tools[Check address<br/>Offer discount<br/>Create payment link]
  tools --> agent
  rules --> log[(Sealed audit log)]
```

**The decision contains no AI text.** Five scikit-learn models predict what the buyer will do, a
small set of formulas turns that into rupees, and the largest number wins. The same order always
gets the same answer.

**The agent chooses steps, never amounts.** Claude decides which tool to use next, five calls at
most. Code writes the messages, keeps the discount within the order's profit limit and refuses a
payment link unless the buyer has agreed and the address is verified.

**Every agent run can be checked later.** The decision it starts from and every tool result go into
a log where each record is sealed with the hash of the one before it, so an edited record is found.

[docs/architecture.md](docs/architecture.md) explains the parts, and
[docs/decisions.md](docs/decisions.md) the reasons behind them.

![One order: moving the sliders changes the forecast and the best option](docs/images/order.png)

## Run it

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and
[Node.js](https://nodejs.org) 26 or newer. uv installs the right Python by itself.

```bash
git clone https://github.com/aditibajpaii/wrysk.git
cd wrysk
uv sync
uv run wrysk pipeline
npm --prefix web ci
npm --prefix web run build
uv run wrysk serve
```

Then open <http://127.0.0.1:8000>. Everything except the agent works without an account.

The agent needs access to Claude, set up before `wrysk serve` starts:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

The map, WhatsApp and payment links are simulated until you switch them on one by one in `.env`.
[`.env.example`](.env.example) lists the settings.

| Command | What it does |
| --- | --- |
| `uv run wrysk pipeline` | Creates the data, trains the models, freezes the policy and scores it |
| `uv run wrysk rate-cases` | Repeats the evaluation for 12 sets of rates in 5 worlds each |
| `uv run wrysk verify` | Checks the audit log and repeats every recorded decision |
| `uv run wrysk serve` | Starts the API and the web app, with the API docs at `/docs` |
| `uv run wrysk openapi` | Writes the API description that the web app's types come from |
| `uv run pytest` | Runs the Python tests |
| `npm --prefix web test` | Runs the web app's tests |

## Built with

| Part | Tools |
| --- | --- |
| Models and evaluation | Python 3.14, scikit-learn, pandas, NumPy |
| Agent | Claude API with tool calling and structured outputs |
| API and data | FastAPI, Pydantic, SQLite |
| Web app | React 19, TypeScript, Vite, Tailwind CSS, TanStack Query |
| Quality | uv, Ruff, ty, pytest, Hypothesis, import-linter, Biome, Vitest, GitHub Actions |

## Limits

- All orders and buyers are simulated. The rupee figures say nothing about a real shop.
- The agent's tests use scripted Claude answers and scripted services. No test calls the real ones.
- There is no login, no hosting setup and no way to receive WhatsApp replies yet.

[docs/limitations.md](docs/limitations.md) has the full list, and what went wrong along the way.

**Consent.** The agent writes to buyers. A real shop needs their clear consent first under India's
DPDP Act, 2023 and TRAI's rules for commercial messages, plus a working opt-out in every message.
This prototype only knows simulated buyers, and its WhatsApp is simulated unless you switch it on.

---

Built by Aditi Bajpai with AI coding tools, September to December 2026. Version 1 was called COD
Sentinel. [MIT license](LICENSE).
