---
name: Shipment tracking check
description: Find orders marked shipped in the last few weeks that customers can't follow or you couldn't defend in a "not received" dispute — no tracking number, no carrier or link, a tracking number reused on another customer's order, or tracking added days late — rank them by value, group them by warehouse, and hand the warehouse a dated fix list.
icon: truck
---

# Goal

Tell {{company.name}}, as of {{today}}, which shipped orders have tracking that is missing, unclickable, reused or late, which warehouse each problem comes from, and how much money sits on orders you couldn't prove you shipped.

Tracking does two jobs after an order leaves the warehouse. Customers use it instead of writing in: "where is my order?" is commonly reported as roughly a fifth of all e-commerce support tickets. And card networks and PayPal ask for it when a buyer says nothing arrived: without a carrier and tracking number tied to the order's address, a "not received" dispute is usually lost. In direct sales and social selling a missing number also lands on the rep, who gets the "where's my stuff?" text from their own customer. Most gaps come from one place: a warehouse or 3PL connection that marks orders shipped without sending the number back, sends it days later, or sends the same number twice.

At the end the user has:

1. A headline: how many shipped orders have a tracking problem, and the value at risk per currency.
2. A **fix list** per warehouse: each order with what's wrong, ready to send to the warehouse or 3PL.
3. **Reused tracking numbers:** numbers that appear on orders going to different customers or addresses.
4. A **late tracking** view: how long after shipping each warehouse adds tracking.
5. A dated record in the project, so the next run shows which problems were fixed and which warehouse keeps repeating them.

# Rules

- **Read-only.** This skill changes no order, fulfillment or tracking record and messages no one. Fluid also doesn't let tracking be added to an order once it shows as shipped or delivered, so the fix is in the warehouse or 3PL system, which then sends the correct number.
- **Talk in plain words.** Name orders by order number, and warehouses, carriers and countries by name. Don't show ids, paths or JSON in the chat.
- **Never add across currencies.** Value at risk is shown per currency.
- **A reused number is a question, not proof.** Two orders sharing a number can be one box holding both, a label printing glitch, or something worse. Say "shared with" and let the warehouse explain.
- **Protect customer details.** Show customer names in the chat only where the user needs them to act; keep emails and addresses out of the chat and out of the saved record. Use order numbers in files.
- If a read is refused or a feature is off, say in plain words which part you couldn't check and carry on with the rest.

# Steps

## 1. Load the last run and set the window

1. Look for `tracking-check/` in the active project with `list_dir`. If there is an earlier run, read the newest file with `read_file` and keep its window, late-tracking threshold and the order numbers it flagged.
2. Ask the user in a `steps` panel, prefilled from the last run if there is one:
   - **Window:** sale dates to check. Default the last 30 days. Work out `<start>` yourself; there is no token for it.
   - **Late tracking threshold:** how long after shipping tracking may arrive before it counts as late. Default 2 days.
   - **Warehouses:** all (default) or a list.
   - **Orders that ship without tracking on purpose (optional):** for example digital-only products, local pickup, or letter mail with no number. Those are left out of the fix list.

## 2. Warehouses

1. `fluid_api("/api/company/v2026-10/warehouses/routing-summary", "GET")` for each warehouse's name and the countries it serves.
2. If that answers 404, call `fluid_api("/api/settings/warehouses", "GET")` for the warehouse list.
3. Keep a map from warehouse id to name. Orders with no warehouse go in an "unassigned" group.

## 3. Find the shipped orders

1. `fluid_api("/api/v202506/orders?status=completed&start_date=<start>&end_date={{today}}&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]` until it is empty.
2. Keep orders whose `fulfillment_status` is `fulfilled` or `partially_fulfilled`. Drop orders whose `financial_status` is `voided` or `refunded`: nothing is at stake on them.
3. For each kept order, keep `id`, `order_number`, `sale_date`, `amount`, `currency_code`, `warehouse_id`, `fulfillment_status`, `status` and the customer's id and name.
4. If more than about 800 orders are kept, tell the user, then check the 800 with the highest `amount` and say how many were left for the next run.

## 4. Read each shipment's tracking

For each kept order: `fluid_api("/api/order_fulfillments?order_id=<id>", "GET")`. For every fulfillment, keep its `created_at` (when it was marked shipped), its `order_item_fulfillments` (which items) and its `tracking_informations[]` (`tracking_number`, `shipping_carrier`, `tracking_url`, `created_at`).

Sort each fulfillment into the first problem that applies:

1. **No fulfillment record:** the order says fulfilled but has no fulfillment. Nothing shows when or what shipped.
2. **No tracking:** a fulfillment with no tracking number, unless the user said that kind of order ships without one.
3. **No carrier or link:** a tracking number with no `shipping_carrier` and no `tracking_url`. The customer sees a number they can't click, and a dispute needs the carrier.
4. **Placeholder number:** a tracking number that is blank-like or obviously not real: fewer than 8 characters, all one repeated character, or words such as "N/A", "none", "shipped", "pending" or "test".
5. **Late tracking:** the tracking `created_at` is later than the fulfillment `created_at` by more than the threshold. Record the delay in hours.
6. **Fine.**

Also collect every tracking number with the order it sits on, for step 5.

## 5. Find reused tracking numbers

1. Group the tracking numbers from step 4, ignoring case and spaces. Keep numbers that appear on two or more **different orders**.
2. For each shared number, call `fluid_api("/api/v202506/orders/<id>", "GET")` for each order and compare the `ship_to` (or `shipping_address`) and the `customer`. Keep only the comparison result: **same customer and address** (likely one box holding both, usually fine), **same address, different customer** (often a household or a rep shipping to themselves), or **different address** (wrong label or a number copied by mistake).
3. Flag "different address" pairs as the most urgent: one of those customers has a number that tracks someone else's parcel, and a dispute on that order can't be won with it.

## 6. Score and group

1. **Value at risk:** for each problem order, its `amount` in its currency. A partly fulfilled order counts once.
2. **By warehouse:** shipped orders checked, orders with each problem, the share with any problem, value at risk per currency, and the median delay for late tracking.
3. **By carrier:** for orders with a carrier, the share with a missing link or late number. A carrier with many missing links may just need its name spelled the way Fluid recognises it; say so.
4. **Since the last run:** order numbers flagged last time that still have the same problem, and whether each warehouse's problem share went up or down.

## 7. Report

Lead with one sentence: how many shipped orders have a tracking problem, the value at risk, and the worst warehouse. For example: "61 of 1,240 orders shipped since November 23 have no usable tracking ($7,980 USD and CA$1,140); 52 of them came from the Dallas warehouse, which also added tracking a median of 3 days late."

Then show, in this order:

1. **Reused numbers going to different addresses:** each pair of order numbers, the shared number and carrier, and the sale dates.
2. **Fix list by warehouse:** order number, sale date, value, the problem, and what the warehouse should send back (the real tracking number and carrier). Biggest value first, top 25 per warehouse in the chat; the full list is in the file.
3. **Late tracking by warehouse:** orders, median and longest delay.
4. **By carrier:** the missing-link and late shares.
5. **What changed since the last run.**
6. **Not checked:** orders left over the cap, unassigned orders, and any part you couldn't read.

Use `order_card` for the three highest-value problem orders when it helps the user recognize them.

Close with one recommendation grounded in the numbers. For example: "Ask the Dallas 3PL to resend tracking for these 52 orders and check why their connection marks orders shipped before it has the label," or "Nearly every missing link is on 'Fedex Ground'; ask the warehouse to send the carrier as FedEx so customers get a clickable link."

## 8. Save the record

1. Write `tracking-check/tracking-check-{{today}}.csv` with `write_file`, one row per problem fulfillment: `order_number, sale_date, warehouse, carrier, problem (no_fulfillment|no_tracking|no_carrier_or_link|placeholder|late|shared_different_address|shared_same_address), delay_hours, amount, currency, shared_with_order_number`. No names, emails or addresses.
2. Write `tracking-check/tracking-check-{{today}}.md` with the inputs, the warehouse and carrier tables, and the headline. The next run reads it in step 1 and compares.
3. Read the CSV back with `read_file` and check its row count matches the problems you found.

# Notes

- **Shipped versus delivered.** Fluid shows an order as delivered only when the warehouse or carrier connection reports it. Don't treat "shipped, not delivered" as lost; this skill checks the tracking itself, not where the parcel is.
- **Tracking links.** Fluid builds a clickable link from the carrier name for the carriers it recognises. A number with a carrier Fluid doesn't recognise and no stored link shows as plain text to the customer.
- **Disputes.** For an order already disputed, use the `finance/chargeback-evidence-pack` skill; it needs the tracking this skill checks.
- **Orders that haven't shipped yet** are the `compliance/late-shipment-notices` skill's job.
