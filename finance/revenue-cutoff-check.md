---
name: Revenue cut-off check
description: At month end, find every paid order that hadn't shipped by the last day of the month, total the revenue that belongs in the next month by currency and country, show what moved since last month, and save a dated schedule your accountant can book from.
icon: calendar-clock
---

# Goal

Give {{company.name}}'s books a clean revenue cut-off for the month that just closed (as of {{today}}).

A customer pays at checkout, but the sale usually isn't revenue until the order ships (or arrives, depending on the company's shipping terms). An order paid on the 30th and shipped on the 2nd belongs in next month's revenue; until then the cash is a liability, usually booked as deferred revenue or customer deposits. Social-selling companies feel this most at month end, when reps push orders in for rank and the warehouse can't ship them all before the books close. Getting it wrong overstates one month and understates the next, and it's one of the first things an auditor tests.

At the end the user has:

1. The **closing schedule**: every paid order not yet shipped at the end of the month, with the amount that moves to next month.
2. The **opening schedule**: orders paid before the month that shipped during it, so their revenue lands in this month.
3. Totals by currency and country, and the change in the deferred balance.
4. A suggested adjusting entry in plain words, for the user's accountant to review.
5. A dated record in the project that next month's run starts from.

This skill reads only. It changes nothing in Fluid and is not accounting advice: the user's accountant decides when control passes to the customer and how to book it.

# Rules

- **Read only.** No `fluid_api` call in this skill uses anything but `GET`.
- **Ship date is the date Fluid recorded the shipment,** the `created_at` of the order's fulfillment. If the warehouse or 3PL sends shipments to Fluid in batches, a recorded date can be a day or more after the box left. Ask about this in step 1 and say how it was handled in the summary.
- **Revenue here means the order's amount without tax.** Tax collected is owed to a tax authority, not revenue, and stays out of every figure.
- **Keep currencies apart.** Total each currency on its own and show the base-currency figure next to it. Never add different currencies together.
- **Talk in plain words.** Name orders by order number, countries and warehouses by name. Don't show ids, paths or JSON in the chat.
- If a read is refused, say in plain words which part you couldn't check and carry on with the rest. If an order's shipments can't be read, list it under "couldn't confirm" with its amount, rather than guessing.

# Steps

## 1. Load the last run and set the terms

1. `list_dir` on `revenue-cutoff/` in the active project. If an earlier run exists, read the newest `<YYYY-MM>.json` with `read_file`. Its closing schedule is this month's starting list.
2. Ask in one `steps` panel, prefilled from the last run when there is one:
   - **Month to close:** default the last full calendar month before {{today}}.
   - **Books time zone:** the time zone the books close in (default the company's).
   - **When is a sale revenue?** "When it ships" (default, the usual case for online sellers on shipping-point terms) or "When it arrives". For "when it arrives", Fluid doesn't record delivery, so ask for typical transit days per country and say every figure using them is an estimate.
   - **Do shipments reach Fluid the same day they leave?** "Yes", or "No, up to N days later". With a lag, an order recorded as shipped up to N days after month end is listed separately as "shipped near the cut-off, check with the warehouse", not moved automatically.
   - **What isn't revenue?** Default: orders with a zero amount (samples, free replacements) and fully refunded or cancelled orders are left out.
3. Work out `<start>` and `<end>`, the first and last day of the month, and `<lookback>`, 90 days before `<start>`.

## 2. Gather the candidate orders

1. `fluid_api("/api/v202604/orders?filter[start_date]=<lookback>&filter[end_date]=<end>&filter[timezone]=<books time zone>&sort=-sale_date&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]` until it's empty.
2. Keep orders whose `financial_status` shows money was taken (`paid`, `marked_paid`, `partially_refunded` or `refund_pending`) and whose `order_status` isn't `cancelled` or `draft`. Leave out `refunded`, `voided`, `marked_free` and anything not yet paid (`pending`, `authorized`, `partially_paid`), and count `partially_paid` orders separately for the user. Leave out zero-amount orders unless the user said otherwise. Keep for each: order number, `sale_date`, `updated_at`, `fulfillment_status`, `amount`, `amount_in_base`, `currency_code`.
3. An order can only fall on the wrong side of a cut-off if it was still unshipped at that date. So an order needs a closer look only when **either** it isn't `fulfilled` now, **or** its `updated_at` is after the cut-off date (a shipment recorded later touches the order). Check against both cut-offs:
   - **Closing:** paid on or before `<end>`; still unfulfilled now, or updated after `<end>`.
   - **Opening:** paid before `<start>`; still unfulfilled now, or updated on or after `<start>`.
   Every other order shipped before the cut-off and needs no more reads.
4. If the first run has no earlier record, build the opening list from this step too. When there is a last run, compare its closing list with your opening list and name any order that differs (for example, one cancelled since).

## 3. Find each candidate's ship dates

For each candidate order:

1. `fluid_api("/api/order_fulfillments?order_id=<order id>&per_page=100", "GET")`. Each shipment has a `created_at`, its items (`order_item_fulfillments`, with `item_id` and `quantity`) and tracking.
2. `fluid_api("/api/v202506/orders/<order id>", "GET")` for its `items` (each with `id`, `quantity`, `total`, `tax` and `discount_amount`), `totals.total_tax`, `amount`, `amount_in_base`, `refunds`, country and `warehouse_id`.
3. Give each item the date its last unit was recorded as shipped, in the books time zone (shift by the transit days for "when it arrives"). An item with no shipment is unshipped.
4. Work out the revenue for the order: `amount` minus `totals.total_tax`, minus refunds already made on it. Split it across items in proportion to each item's `total` minus `discount_amount`; shipping, fees and order discounts follow the items. When every item shipped on the same side of the cut-off, the whole order goes there.

Do the reads in batches of 20 and tell the user how far along you are on long months.

## 4. Build the schedules

- **Closing schedule:** for each order paid on or before `<end>`, the part of its revenue whose items shipped after `<end>` or haven't shipped. This moves to next month.
- **Opening schedule:** for each order paid before `<start>`, the part whose items shipped between `<start>` and `<end>`. This belongs in this month.
- **Near the cut-off:** orders recorded as shipped within the user's lag after `<end>` (when they gave one), listed apart for the warehouse to confirm.
- **Couldn't confirm:** orders whose shipments couldn't be read.

For each schedule, total the revenue by currency (with base currency alongside) and by country, and count the orders.

Then compute:

- **Change in deferred revenue** = closing total minus opening total, per currency.
- **Long waits:** closing-schedule orders paid more than 30 days before `<end>`. These may be lost shipments, preorders or orders a customer is owed a notice on.
- **Concentration:** the warehouses and products behind most of the closing total, and how much of it was paid in the last three days of the month.

## 5. Show the result

Lead with one sentence, for example: "$48,210 of October's paid orders hadn't shipped by October 31 and belongs in November; $31,940 of orders paid in September shipped in October, so October's revenue goes up by $31,940 and down by $48,210."

Then a short Markdown summary:

1. Totals table: currency, opening, closing, change, order counts.
2. By country.
3. The suggested adjusting entry in plain words, per currency: reduce this month's revenue by the change and record it as deferred revenue (or the reverse when the balance fell). Say the accountant confirms the accounts and the terms.
4. Long waits, with order numbers, and an offer to run `compliance/late-shipment-notices` with `run_skill` for them.
5. Near the cut-off and couldn't confirm, with amounts.
6. What the figures rest on: ship dates as recorded in Fluid, the lag answer, the transit days if any, and that tax is excluded.

Offer the full order lists as a downloadable CSV in the project if the user wants them.

## 6. Save the record

`write_file` to `revenue-cutoff/<YYYY-MM>.json`: the month, the terms from step 1, the closing schedule (order number, sale date, unshipped revenue, currency, base amount, country), the opening schedule, the totals, and the date of the run. Also `write_file` `revenue-cutoff/<YYYY-MM>.md` with the summary from step 5. Next month's run reads the JSON as its opening list.
