# Decisions

Why WRYSK is built the way it is. Each entry says what was chosen, why, and what it costs.

## 1. Use one profit formula for all three options

Cash, OTP and online payment go through the same function, with the same three endings: the buyer
drops out, the parcel is delivered, the parcel comes back.

- **Why:** earlier drafts had one formula per option, and they disagreed about discounts, fees and
  returns.
- **How costs fall:** the OTP is paid for every attempt. Packing and shipping are paid only when
  the parcel leaves. The cash fee is paid on delivery. The online fee is paid with the payment and
  not refunded. A failed parcel costs the way back plus the expected damage, and undamaged goods
  keep their full value.
- **Cost:** these are assumptions in `configs/policy.json`, not a real shop's contract.

## 2. Send impossible orders to a person, without a price

An order with a missing or impossible field becomes `review`. It gets no expected profit and is
never compared with the three options.

- **Why:** pricing a human check would need a guess about how often people are right.
- **Cost:** the evaluation says nothing about review.

## 3. Predict only what the formula needs

Five models, one per chance in the profit formula. Logistic regression and gradient boosting
compete, each as it is and with two kinds of calibration. The lowest Brier score on validation
orders wins.

- **Why:** the formula multiplies chances by rupees, so a 30% must really mean 30%. Brier score
  rewards that.
- **Cost:** these models predict outcomes. They do not prove that an OTP *causes* fewer returns.

## 4. Score what happened, not what was predicted

The policy chooses with its predictions. The evaluation then looks up the simulated outcome of the
chosen option and counts that money.

- **Why:** a model that is too optimistic would otherwise reward itself.
- **Intervals:** the 95% ranges come from drawing the buyers 1,000 times at random, each buyer with
  all of their orders (a bootstrap).

## 5. Keep the simple rules that can win

Every result is compared with cash for everyone, an OTP for everyone, online payment for everyone,
an OTP above a risk cutoff, and a price rule. The price rule is WRYSK's own formula with five plain
averages from the training orders, so only the price of an order can change its choice.

- **Why:** without the OTP rule, WRYSK would look like a clear success. With it, the honest answer
  is that a simple rule is enough at today's rates. The price rule goes one step further. Everything
  except the models is the same, so the difference is what the models add.

## 6. Freeze first, score after

Training uses the first 17,000 orders. Cutoffs are chosen on validation orders. The models, the
policy and the orders are then sealed with SHA-256 hashes, and only after that the last 3,000
orders are scored.

- **Why:** choosing anything after seeing the score makes the score too good.
- **Cost:** a changed cost or model needs a full `wrysk pipeline` run.

## 7. Let Claude pick the steps and code pick the numbers

The tools take no input. Code sets the discount, writes the messages, creates the link and works
out the next step from the tool results.

- **Why:** a language model can invent a number or misread a reply. An invented number has no way
  in, because the tools take no input. A misread reply does: at worst, the shop gets a payment link
  that the buyer never agreed to.
- **Cost:** the messages are fixed templates, so they do not adapt to the buyer.

## 8. Set the simulator's rates from published figures

Until version 3 of the simulator the five average rates were invented, and they largely decided who
won. Now each one follows the source closest to these buyers, whichever policy it helps.

| Rate | Chosen | What the sources say |
| --- | --- | --- |
| Cash orders that come back | 24.2% | 24.15% from April to September 2025 and 22.3% for the 2025 financial year, both worked out by [Voxmiro](https://voxmiro.com/cod-rto-benchmarks-india) from Meesho's filing. [ClickPost](https://www.clickpost.ai/blog/ecommerce-rto-statistics-india) reports 37.51% on its own network |
| Buyers who finish the OTP | 93% | An [OTP vendor](https://www.messagecentral.com/blog/sms-otp-ecommerce-india) says about 7% of cash orders fail the check. The same page says 1–2% of users give up |
| Returns an OTP prevents | 35% | An [agency](https://www.thegrowthagency.in/blogs/otp-verification-cod-rto) says 30–40%, the OTP vendor 15–25% |
| Buyers who stay when cash is removed | 71% | A [vendor guide](https://base.com/en-IN/blog/convert-cod-orders-to-prepaid/) reports losing 28–38% of customers. [Another agency](https://aimnlaunch.com/cod-vs-prepaid-in-indian-ecommerce/) reports 30–50% fewer orders |
| Online-paid orders that fail | 8% | A [checkout vendor](https://www.1checkout.ai/post/what-is-a-prepaid-order) says 7–9% for buyers moved from cash. Meesho's 3.6% covers all prepaid orders |

- **Not tuned:** the 15–25% figure for OTPs turned up after the test had been scored. Using it would
  have helped WRYSK, so the rate stayed at 35% and `wrysk rate-cases` reports the 20% case
  next to it.
- **Two cases have no source:** 79% for the OTP is the invented rate of version 2, and 80% for
  buyers who stay is a stress test. The 79% case is also the only one WRYSK wins.
- **Cost:** only the Meesho figures come from a company filing.

## 9. Build the web app with Vite, not Next.js

- **Why:** Next.js pays off when a server renders pages. Here Python is the server, and every page
  is an interactive view of its API. With Vite the web app is a folder of static files that FastAPI
  serves, so one process runs everything.
- **Cost:** no server-rendered pages, which a public website would want for search engines.

## 10. Generate the web app's types from the API

FastAPI describes its endpoints in `web/openapi.json`, and the TypeScript client is generated from
that file.

- **Why:** the order and decision shapes exist once, in Python.
- **Cost:** after an API change, `uv run wrysk openapi` and `npm --prefix web run prepare` must run.
  A test fails when the file is out of date.

## 11. Keep the audit log in SQLite

- **Why:** many runs can write at the same moment, and SQLite lets one write finish before the next
  starts. It needs no server and comes with Python.
- **Cost:** it fits one computer. Several servers would need a shared database.

## 12. Save the models with skops, not pickle

- **Why:** opening a pickle file can run any code hidden in it. skops loads only known types. The
  first version's pickle also could not be opened by any program but the one that wrote it.
- **Cost:** a new kind of model may need its type added to the trusted list.

## 13. Leave out what the project does not need

No agent framework, vector database, message queue or container.

- **Why:** the agent loop is about 50 lines, there are no documents to search, and everything runs
  in one process.
