---
name: Open card holds
description: Find card holds still tying up customers' money with no sale behind them (checkouts that never became an order, cancelled orders, a second hold beside a paid charge) and open orders whose hold will lapse before it is captured, then release the ones you approve and hand over a list for the payment provider.
icon: credit-card
---

# Goal

Find every card hold (an authorization) that {{company.name}} placed in the last 30 days and never captured or released. A hold that is never used still blocks the customer's money for up to a week or more: they see a "pending" charge for an order that was cancelled or never happened, call support or their bank, and sometimes dispute the real charge next to it. Card networks also charge a fee for holds that are left neither captured nor released. On the other side, an open order whose hold lapses before it is captured is a sale that can no longer be collected without asking the customer to pay again.

Fluid releases most stranded holds on its own. This skill finds the ones that are still open after that, sorts them by what to do, and writes one report file in the active project. The only change it makes in Fluid is cancelling an open order the user approves, which releases that order's hold, one order at a time.

Today is {{today}}.

# Rules

- **Read first, write only with approval.** The only write is `PATCH /api/v2/orders/<id>/cancel`, and only for an order the user picked, each behind its own `human_in_the_loop` card. Never batch cancels.
- **Never cancel an order that should ship.** Cancelling releases the hold, and the sale is gone. Ask whether the customer still wants the order before you propose a cancel.
- **Leave holds younger than 24 hours alone.** Checkout may still be finishing, and Fluid's own clean-up has not had its turn.
- **Don't promise customers a date.** Draft the note; the user sends it.
- **Plain words in chat.** Order numbers, customer names, amounts with currency, days held, and the payment account's name. Keep transaction ids, cart tokens and gateway ids in the file and in the "for the payment provider" list only.

# Steps

## 1. Set the window

Look back 30 days ending {{today}}, unless the user names another window. Use these ages, counted from the hold's `created_at`:

- **Fresh:** under 24 hours. Skip.
- **Lapsing soon:** 5 to 7 days. Most online card holds run out after about 7 days, so an open order in this range needs capturing or releasing now.
- **Lapsed:** over 7 days. The bank has probably dropped the hold already. Some card types keep it for up to 30 days, so it still belongs on the list.

Say the window and the ages in one line before you start.

## 2. Find successful holds

Page through successful authorizations, newest first:

`fluid_api("/api/v202506/transactions?payment_action=authorize&status=success&type=live&sorted_by=created_at_desc&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]`. Stop when a row's `created_at` is before the window start.

From each row keep `id`, `amount`, `currency_code`, `created_at`, `cart_id`, `cart_token`, `customer_name`, `transaction_id`, `voided_at`, `integration_class`, `test_transaction` and `payment_account.display_name` / `payment_account.reporting_name`. Drop rows where `test_transaction` is true, rows already marked `voided_at`, and rows younger than 24 hours.

If more than 500 holds remain, work the oldest 500 first and say how many are left for the next run.

## 3. Check what happened to each hold

For each hold, read every payment row on its cart once:

`fluid_api("/api/v202506/transactions?cart_id=<cart_id>&sorted_by=created_at_asc&page[limit]=100", "GET")`

Then decide, using only rows whose `status` is `success`:

- **Released:** a `void` or `cancel` row whose `parent_id` is the hold's `id`, and together those rows cover the hold's `amount`; or a `void` row whose parent is a `capture` that carries the hold's own `transaction_id` (some gateways release the whole hold that way). Drop it.
- **Captured in full:** `capture` or `settle` rows whose `parent_id` is the hold's `id` add up to the hold's `amount`. Drop it.
- **Partly captured:** those captures add up to more than 0 but less than the hold. The rest is still held.
- **Never captured:** no capture and no release.

Also note whether the cart has a **separate** successful `purchase` or `capture` that is not a child of this hold: that means the customer paid another way and this hold is a leftover.

## 4. Find the order behind each open hold

For every hold still open after step 3:

`fluid_api("/api/v202604/orders?filter[cart_token]=<cart_token>", "GET")`

If an order comes back, read it once:

`fluid_api("/api/v202506/orders/<id>", "GET")`

From `order` keep `order_number`, `first_name`, `last_name`, `email`, `order_status`, `financial_status`, `fulfillment_status`, `is_cancellable` and `cancel_context`.

## 5. Sort each open hold into one class

Give every open hold the first class that fits:

1. **Held twice.** The cart shows a separate successful charge (step 3) and this hold is still open. The customer was charged and also sees a hold for the same order. Any age counts.
2. **No order.** No order came back for the cart. Checkout stopped after the hold, so nothing will ever capture it.
3. **Cancelled, still held.** `order_status` is `cancelled` or `archived`, and the hold is open.
4. **Open order, not captured.** The order is not cancelled and the hold is never captured. Split it by `cancel_context` and status:
   - `order_status` `pending_review`: the order is in the fraud queue. Point the user to **Fraud review queue** and flag any that are lapsing soon or lapsed.
   - `cancel_context` `inflight_capture`: a capture is already under way. Leave it and recheck next run.
   - `cancel_context` `void_authorization`: cancelling this order would release the hold.
   - `cancel_context` `pending_hold`: Fluid cannot release this hold (some payment methods don't allow it). It will drop off on its own; cancelling won't speed that up.
   - Then mark each one **lapsing soon** or **lapsed** by age. A lapsed hold on an order that should ship means the money must be collected again.
5. **Partly captured.** The order took less than the hold, so the rest is still blocked on the customer's card until it lapses.

## 6. Look for patterns

- **By payment account:** count open holds per `payment_account` name in classes 1 to 3. Several on one account usually means its releases are failing, not a one-off.
- **By class:** count and total per currency.
- **By age:** how many in each class are older than 7 days.

## 7. Write the file and report

Write `payments/open-card-holds-{{today}}.csv` with `write_file`, one row per open hold, oldest first. Columns: `class (held_twice|no_order|cancelled_still_held|open_order|partly_captured), order_number, customer_name, customer_email, held_amount, still_held_amount, currency, held_at, days_held, age (lapsing_soon|lapsed|-), order_status, cancel_context, payment_account, gateway_transaction_id, cart_token`. Read it back with `read_file` and check the row count.

Then report in chat. Lead with one line: how many customers have money held with nothing behind it, and how much in total per currency.

1. **Customers held twice or held for nothing** (classes 1 to 3): a table of order number (or "no order"), customer, amount held, days held and payment account. Oldest first.
2. **Open orders about to lose their hold** (class 4, lapsing soon or lapsed): order, customer, amount, days held, order status, and one line on what to do: capture it before it lapses, cancel it if the customer is not going ahead, or ask the customer to pay again if it has lapsed and the order should ship.
3. **In the fraud queue:** a count, with any that are lapsing soon named.
4. **For the payment provider:** for each payment account in classes 1, 2, 3 and 5, a short list the user can paste into the provider's support form or use in its dashboard to release the hold: order number (or "checkout without an order"), amount, date held and gateway transaction id. These are the only ids you show in chat.
5. **Partly captured:** a count and total still held, with the oldest.
6. **Patterns** from step 6, worded neutrally, each with one next step.
7. Where the file is.

Then draft one short, plain note per customer in classes 1 to 3 the user can send: that the pending amount on their card is a hold, not a charge, that it is being released, and that their bank decides when it disappears, usually within a few business days. No dates you can't back up. Show them; don't send them.

If nothing is open, say so in one line, write no file, and stop.

## 8. Release a hold by cancelling the order (only when the user asks)

Only for class 4 orders whose `cancel_context` is `void_authorization`. For each order the user picks:

1. Ask whether the customer has really stopped the order. If they still want it, don't cancel; tell the user to capture it or ask the customer to pay again.
2. Read the order again with `fluid_api("/api/v202506/orders/<id>", "GET")`. If `order_status`, `financial_status` or `cancel_context` changed since the scan, or `is_cancellable` is false, stop and show the user what changed.
3. Ask whether the stock should go back on sale. The default is yes.
4. Propose it with `human_in_the_loop` (source `agent`, title `Cancel order <order number> and release its <amount> <currency> card hold`, a fresh `suggestion_id` of `fluid-api:<random>`), with the days held and the customer's reason in the card. END YOUR TURN and wait.
5. After approval: `fluid_api("/api/v2/orders/<id>/cancel", "PATCH", { "reason": "Released card hold: <customer's reason>", "restock_all_items": <true|false> })`. If Ask before making changes is on and the call is refused for it, call again with the same body plus the approved `approval_id`.
6. Read the result:
   - **200**: cancelled. Read the cart's payments again with the step 3 call and confirm a successful `void` row now points at the hold.
   - **422**: show the reason in plain words. "Capture is in flight" means leave it for the next run. Don't retry in this run.
   - **403**: the user lacks the Cancel and delete orders permission. Say so and stop.

Report each cancel with the order number, the amount released and the outcome.
