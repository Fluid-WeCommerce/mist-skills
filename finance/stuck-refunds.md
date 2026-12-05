---
name: Stuck refunds
description: Find refunds customers are still waiting for — ones the payment provider accepted but never settled, ones paid out but never recorded in Fluid, and ones that failed with no retry — age them, draft a note for each waiting customer, and retry a failed refund only when you approve it.
icon: hourglass
---

# Goal

Make sure every refund {{company.name}} promised has actually reached the customer. A refund can look done in the admin and still be stuck: the payment provider accepted it but never settled it, the gateway paid it out but Fluid never recorded it, or the provider declined it and nobody tried again. Customers who don't see their money within about ten business days call their bank, and the bank opens a "credit not processed" chargeback, which costs a fee and counts against the company's dispute ratio. An unrecorded refund also leaves the order's refunded total, volume and tax figures wrong.

This skill reads Fluid, writes one report file in the active project, and makes no change in Fluid except a refund retry the user approves, one order at a time.

Today is {{today}}.

# Rules

- **Never resend a refund that is waiting on the provider.** Fluid's own docs say a second request would refund the customer twice. Only a refund that **failed** can be retried, and only after approval.
- **One approval per retry.** Each retry goes through `human_in_the_loop` on its own card. Never batch refunds.
- **Read the order again right before any retry.** If anything changed since the scan, stop and show the user the change.
- **No promises to customers.** Draft the note; the user sends it. Don't quote a date the provider hasn't confirmed.
- **Plain words in chat.** Order numbers, customer names, amounts with currency, days waiting and the payment account's name. Keep transaction ids and provider refund ids in the file and in the "check with the provider" list only.

# Steps

## 1. Set the window

The look-back is 60 days ending {{today}}, unless the user names another. Two thresholds, in business days since the refund was requested (skip Saturdays and Sundays):

- **Watch:** 5 business days.
- **Overdue:** 10 business days. That is when card networks tell customers to call their bank.

Say the window and thresholds in one line before you start.

## 2. Find refund attempts

Page through refund transactions, newest first:

`fluid_api("/api/v202506/transactions?payment_action=refund&sorted_by=created_at_desc&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]`. Stop when a row's `created_at` is before the look-back start.

From each row keep `status`, `amount`, `currency_code`, `created_at`, `cart_token`, `transaction_id`, `response_message`, `customer_name`, `test_transaction` and `payment_account.display_name` / `payment_account.reporting_name`. Drop rows where `test_transaction` is true.

Sort each row into a bucket by `status`:

- `success`: done. Keep it only to match against failures in step 4.
- `pending`, `sent`, `unsent`, `received`: **waiting**.
- `declined`, `error`, `expired`: **failed**.

## 3. Find orders holding money in flight

Page through the orders sold in the look-back plus 30 days (a refund often comes weeks after the sale):

`fluid_api("/api/v202604/orders?filter[start_date]=<look-back start − 30 days>&filter[end_date]={{today}}&sort=sale_date&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]` until it is null.

Keep an order when its `financial_status` is `refund_pending`, or its `in_flight_refund_total` is above 0.

Then, for every order you kept here and every order behind a **waiting** or **failed** transaction from step 2, read the order once. Find the order behind a transaction with `fluid_api("/api/v202604/orders?filter[cart_token]=<cart_token>", "GET")`, then:

`fluid_api("/api/v202506/orders/<id>", "GET")`

From `order` read `order_number`, `first_name`, `last_name`, `email`, `currency_code`, `amount`, `refundable_amount`, `refunds[]` (each `amount`, `reason`, `created_at`), `financial_status`, `in_flight_refund_total` and `pending_refunds[]`. Each pending refund carries `state`, `amount`, `requested_at` and `provider_refund_id`.

Stop at 300 order reads. If more remain, take the oldest first and say how many are left for the next run.

## 4. Classify each stuck refund

Give every stuck refund one class. Count business days from `requested_at` (or the transaction's `created_at`) to {{today}}.

1. **Paid out, not recorded** — a `pending_refunds` entry with `state` `unrecorded`. The customer has their money, but Fluid hasn't written the refund, so the order's refunded total, volume and tax report are wrong, and the reserved amount blocks further refunds. Any age counts. Fluid records it the next time that order is refunded, so do **not** create a refund to force it: list it for Fluid support.
2. **Waiting on the provider** — a `pending_refunds` entry with `state` `awaiting_provider`, or a **waiting** transaction. Mark it watch or overdue by the thresholds; skip anything younger than the watch threshold.
3. **Failed, not retried** — a **failed** transaction where the order shows no later refund for that amount (no `refunds[]` entry and no **success** transaction for the same `cart_token` created after it) and `refundable_amount` is still at least the failed amount. Keep `response_message` as the reason.
4. **Failed, retried** — a failed transaction followed by a refund that covers it. Not stuck; count it in the summary only.

A refund the customer already got some other way (store credit, a check) shows up as a failed refund with no retry. You can't tell from Fluid, so ask before you retry (step 6).

## 5. Look for patterns

- **By payment account:** count waiting and overdue refunds per `payment_account` name. Several overdue on one account usually means a provider problem, not one customer's bank.
- **By failure reason:** group failed refunds by `response_message`. Common causes are a capture that hasn't settled (a void may be needed instead), a closed or expired card, and a refund window the provider no longer allows.
- **Money waiting:** total per currency for each class.

## 6. Write the file and report

Write `refunds/stuck-refunds-{{today}}.csv` with `write_file`, one row per stuck refund, oldest first. Columns: `class (unrecorded|awaiting_provider|failed), order_number, customer_name, customer_email, amount, currency, requested_at, business_days_waiting, status (watch|overdue|-), payment_account, provider_refund_id, transaction_id, reason`. Read it back with `read_file` and check the row count.

Then report in chat. Lead with one line: how many customers are waiting for how much money, and how many are overdue.

1. **Overdue now:** a table of order, customer, amount, payment account and days waiting. Biggest risk first (oldest, then largest).
2. **Check with the provider:** for each payment account with an overdue or unrecorded refund, a short list the user can paste into the provider's support form: order number, amount, date requested and provider refund id. These are the only ids you show in chat.
3. **For Fluid support:** the paid-out-but-not-recorded refunds, with order number, amount and provider refund id, and one line on why they matter.
4. **Failed refunds:** order, customer, amount and the reason in plain words, with what to try: retry, a void if the payment never settled, or another refund method if the card is closed.
5. **Watch list:** refunds between the watch and overdue thresholds, as a count with the oldest.
6. **Patterns** from step 5, worded neutrally, each with one next step.
7. Where the file is.

Then draft one short, plain note per overdue customer the user can send: the refund amount, the date it was sent, that card refunds can take up to ten business days to post, and that the team is checking with the payment provider. No dates you can't back up. Show them; don't send them.

If nothing is stuck, say so in one line, write no file, and stop.

## 7. Retry a failed refund (only when the user asks)

For each failed refund the user picks:

1. Ask whether the customer was already paid another way. If yes, skip it.
2. Read the order again with `fluid_api("/api/v202506/orders/<id>", "GET")`. If `refundable_amount` dropped below the amount, a new refund appeared in `refunds[]`, or `pending_refunds` is not empty, stop and show the user what changed.
3. Propose it with `human_in_the_loop` (source `agent`, title `Retry refund <order number>: <amount> <currency>`, a fresh `suggestion_id` of `refund-retry:<order number>:<short random suffix>`), with the original failure reason in the card. End your turn and wait.
4. After approval: `fluid_api("/api/refunds", "POST", { "order_id": <id>, "type": "partial", "amount": "<amount>", "reason": "Retry of failed refund from <date>" })`. Use `"type": "all"` only when the failed refund was the whole order and nothing has been refunded since.
5. Read the result:
   - **201**: refunded. Confirm with the order's `refunds[]`.
   - **202**: the provider accepted it but hasn't settled it. Tell the user it is now waiting on the provider and must not be sent again; it will show up in the next run if it stalls.
   - **422**: show the reason from `errors.payment` in plain words and stop. Don't retry it again in this run.

Report each retry with the order number, the amount and the outcome.
