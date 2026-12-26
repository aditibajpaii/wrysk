# Limitations and lessons

## What the numbers do not prove

- **Everything is simulated.** The average rates follow published figures, but which order fails is
  invented. The rupee figures hold for this simulator and these costs only.
- **WRYSK does not beat the best simple rule.** A price rule without AI earns ₹2.99 more per order in
  the test and ₹6.84 more over five worlds. Even perfect choices would beat it by only ₹4.24.
- **The model for cash returns is moderate.** It reaches a PR-AUC of 0.444 when 27% of the orders
  come back. Between 10% and 50%, where 2,748 of the 3,000 orders are, its chances miss by less than
  3 points. Above 50%, for 234 orders, they miss by 7 to 15 points.
- **No cause is shown.** The simulator knows how each order would have ended under all three options.
  A real shop sees only the one it used and would need a randomized test.
- **Each order stands alone.** An OTP may annoy a loyal buyer who then orders less. That cost is
  missing, and it would count against the OTP rule. Chosen options also do not change a buyer's
  later history.
- **Some choices are left out:** a second delivery attempt, partial refunds, exchanges and the
  choice of courier.

## What the agent cannot do yet

- **It has only met scripted answers.** The tests replace Claude, the map, WhatsApp and the payment
  service. How well real Claude or real buyers behave is not measured.
- **Its extra profit is an expectation.** The report compares expected profit before and after the
  run. No parcel was delivered.
- **It rarely has something to offer.** The limit asks how much the shop can give away and still
  match its plan. It ignores that a bigger discount convinces more buyers. So 2,187 of the 3,000
  test orders get no discount, and only 128 can get an offer at all.
- **It does not remember.** Each run starts fresh. A buyer's reply has to be sent along with the
  request, because there is no way to receive WhatsApp messages yet. Two runs for the same order
  message the buyer twice.
- **It stops at the link.** WRYSK gives the link to the shop and does not send it to the buyer. It
  sets no end date, so Razorpay's six months apply, and it does not notice the payment.
- **Live WhatsApp needs an approved template.** Businesses may not start a chat with free text,
  which is what the code sends.

## What a real shop would need

- A login, hosting, monitoring and rules for deleting personal data. The server only listens on
  your own computer.
- The buyer's consent and a working opt-out, see the README.
- A stronger log. Editing or removing an old record is found, but removing the newest ones is not.
  Someone who can write the file could also seal it again from the start.
- A look at who sees what. Claude reads the address and the reply. In live mode Google gets the
  address, Twilio the phone number and the message, Razorpay the phone number, the amount and the
  order number.

## What went wrong, and what it taught

1. **The model lost to a simple rule.** In the first version WRYSK earned ₹207.74 per order and an
   OTP cutoff ₹242.89. Nothing was tuned afterwards. The simple rules stayed in the comparison.
2. **The past knew the future.** Version 1 added an order's result to the buyer's history the moment
   the order was placed. Now a result counts from the day it was known, and a test checks it.
3. **The festive season was missing.** In version 2 no training order was from October or November,
   but half of the test orders were. Now the orders span two years.
4. **Invented rates picked the winner.** Three of the five average rates in version 2 were outside
   every published range. They now have sources, and the cases WRYSK loses are shown too.
5. **A discount looked cheaper than it was.** An early formula cut the discount from the margin
   instead of the price. All options now share one formula.
6. **A leak check was too weak.** Looking for suspiciously good columns proves little. Now the
   history is recomputed, the answers live in another file, and a model trained on shuffled answers
   must score like a coin flip. It scores 0.49.
7. **The agent kept asking after a no.** It still told the shop to ask for online payment when the
   buyer had just refused. The next step is now the better of cash and OTP.
8. **The strongest simple rule was missing.** WRYSK seemed to win 4 of the 12 situations in
   `wrysk rate-cases`. Then the price rule joined, its own formula with plain averages, and 1 win was
   left. A model now has to beat its own averages first.
