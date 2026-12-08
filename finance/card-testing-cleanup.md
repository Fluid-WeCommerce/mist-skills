---
name: Card-testing cleanup
description: Find out whether someone used checkout to test stolen cards, date the run, list every charge and order that got through on a tested card, refund and hold only what you approve, and give your payment provider the facts it needs.
icon: shield-x
---

# Goal

Check {{company.name}}'s checkout for card testing in the 30 days to {{today}}, and clean up after any run you find. Card testers feed stolen card numbers through a store's checkout to learn which ones work. Most attempts are declined, but a few are approved, and each approved charge on someone else's card turns into a dispute weeks later, along with any order that ships. Card networks and payment providers also count the attempts against the store, and a run left alone can get the payment account restricted. This skill finds the run, shows how big it was, and lists what got through so each item can be refunded or stopped before it ships.

# Rules

- **Read first, write only with approval.** The only writes are refunds, and each one goes through a `human_in_the_loop` card. At most 3 cards per turn, then END your turn and wait.
- **Facts, not accusations.** A checkout that tried many cards is a warning sign. A real customer who mistypes a card twice is not a tester. Say "likely card testing" and give the counts.
- **Refunding doesn't stop a shipment.** Before refunding an unshipped order, tell the user to hold it in the warehouse or in Fluid admin.
- **Never retry, charge or vault a card**, and never contact a tester.
- **Talk in plain words.** Name orders by number, give amounts with currency, and describe cards as "card ending 4242". Don't show ids, paths, card fingerprints or JSON in the chat.

# Steps

## 1. Is there a run?

1. `fluid_api("/api/v202604/analytics/payments/overview?from=<30 days before {{today}}>&to={{today}}&flow=checkout", "GET")`. If it returns 422 or 400, try a 14-day range.
2. From the response keep:
   - `summary.card_approval_rate` and `previous_summary.card_approval_rate`
   - `days[]` (`date`, `attempt_count`, `declined_count`, `checkout_count`, `successful_checkout_count`)
   - `decline_reasons[]` (`category`, `declined_count`, `checkout_count`)
   - `multi_card_checkouts[]` (`email`, `card_count`, `attempt_count`, `declined_count`, `approved`, `last_attempt_at`)
3. **Spike days:** a day whose `declined_count` is at least 3 times the median of the other days and at least 20 declines above it.
4. **Signs of testing:** `never_retry` (wrong number, security code, expiry or address check) and `card_gone` (lost, stolen, closed) taking a much bigger share of declines than they did before, card approval falling against the previous period, and checkouts that tried 3 or more cards.
5. If there is no spike day, no checkout with 5 or more cards, and card approval hasn't fallen by more than 5 points, say so in two lines (the approval rate and the largest multi-card checkout) and stop.

## 2. Map the run

Read the declined attempts across the spike days and any day with a multi-card checkout:

1. `fluid_api("/api/v202506/transactions?status=declined&type=live&sorted_by=created_at_desc&page[limit]=100", "GET")`. Follow `meta.pagination.next_cursor` as `page[cursor]` and stop once `created_at` is before the first spike day. If that would be more than 50 pages, stop there and say the counts are a floor.
2. Group attempts that share a `cart_id` (or `cart_token`) or a `customer_id`. A group is a **likely tester** when it tried 3 or more different `card_id` values, or most of its declines are `never_retry` or `card_gone`, or many attempts landed within a few minutes. Note small amounts, since testers often use the cheapest product.
3. For each group keep: first and last attempt time, attempts, different cards, declines by `decline_class`, `amount` and `currency_code`, `country_code`, the payment account's `display_name`, and the email from step 1 when it matches.
4. Work out the run's window (first to last attempt), total attempts, total declines, how many different cards, and which payment accounts were hit.

## 3. Find what got through

For each likely tester group:

1. Approved charges: `fluid_api("/api/v202506/transactions?cart_id=<cart_id>&status=success&type=live", "GET")`, and for groups with a customer, `fluid_api("/api/v202506/transactions?customer_id=<customer_id>&status=success&type=live", "GET")`. Keep only rows inside the run's window. Note `action`, `amount`, `card_display`, `refunded_amount` and `voided_at`.
2. Orders: `fluid_api("/api/v202506/orders?customer_id=<customer_id>&start_date=<run start>&end_date=<run end>&page[limit]=100", "GET")`, or `search=<email>` when there is no customer id. For each, `fluid_api("/api/v202506/orders/<id>", "GET")` and keep `order_number`, `status`, `financial_status`, `fulfillment_status`, `amount`, `currency_code`, `refundable_amount`, `refunds[]` and `pending_refunds`.
3. Sort what got through into:
   - **Held for review:** orders with status `pending_review`. Leave the decision to the `finance/fraud-review-queue` skill.
   - **Paid, not shipped:** stop the shipment, then refund.
   - **Already shipped:** refund, and note the goods are likely lost.
   - **Charge with no order:** an approved charge or hold the tester used only to check the card. Refund it if captured. If it's only an authorization, say it will lapse on its own.
   - **Already refunded:** listed for the record only.

## 4. Report

Lead with one line: "Likely card testing from <start> to <end>: <attempts> attempts on <cards> cards, <n> got through worth <total>." Then:

1. **The run:** window, attempts, declines by reason in plain words, payment accounts hit, the busiest hour, and approval before, during and after.
2. **What got through:** one table per group from step 3 (order number or "charge only", amount, card ending, status, what to do).
3. **Ask your payment provider:** a short paragraph the user can paste. It should give the payment account, the run's window, the number of attempts and approved test charges, and ask what limits or rules the provider can turn on for that account (attempt limits, bot checks at checkout, blocks on the cards used). Say that Fluid's own checks can't be changed from this skill.
4. **Watch:** if attempts are still arriving today, say so first and suggest running this again tomorrow.

If the user wants it, run `finance/fraud-review-queue` with `run_skill` for the held orders.

## 5. Refund what you approve

Offer refunds for paid-not-shipped orders, shipped orders and captured charge-only payments with an order. For each, up to 3 per turn:

1. Confirm the user has held any unshipped order.
2. Read the order again with `fluid_api("/api/v202506/orders/<id>", "GET")`. If `refundable_amount` is zero, a refund appeared in `refunds[]` or `pending_refunds` is not empty, skip it and say why.
3. Propose it with `human_in_the_loop` (source `agent`, title `Refund card-testing order <order number>: <amount> <currency>`, a fresh `suggestion_id` of `card-testing-refund:<order number>:<short random suffix>`), and give the card ending and the run's window in the card. END YOUR TURN.
4. After approval: `fluid_api("/api/refunds", "POST", { "order_id": <id>, "type": "all", "reason": "Card testing: charge on a tested card during <run window>" })`.
5. Read the result: **201** refunded; **202** accepted by the provider but not settled, so don't send it again; **422** show the reason in plain words and leave it.

A captured charge with no Fluid order can't be refunded from here. List it for the user to refund in the payment provider's dashboard.

Finish with what was refunded, what is waiting on the provider, what the user must do by hand, and the total value returned.
