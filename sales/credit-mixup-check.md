---
name: Credit mix-up check
description: Before the month closes for commissions, find customer orders credited to a rep other than the one the company's credit rule points to, sort real mix-ups from intended credit, and move only the orders you approve to the right rep.
icon: git-compare-arrows
---

# Goal

Before {{company.name}}'s commission month closes, find every customer order in the open month whose volume went to a different rep than the company's own credit rule says it should. Fix the real mix-ups while there is still time, so the right rep ranks and gets paid and nobody has to write in after close asking "why isn't my customer's order showing for me?"

Why it matters. A rep whose customer's order lands on someone else's volume can miss a rank by a few points. They usually find out after the run, when the fix means a manual adjustment in the back office and an unhappy rep. Most mix-ups have a small number of causes: a customer who used another rep's link, an order an admin placed on a customer's behalf, a customer moved to a new rep after they ordered, or a rep who left. This skill finds them while they are still cheap to fix.

# Rules

- **Read first, write only with approval.** Nothing changes until the user approves a card. Every credit change is one `fluid_api` PATCH gated by `human_in_the_loop`.
- **At most 3 approval cards per turn**, then END your turn and wait for the clicks.
- **The company's rule decides, not you.** Step 1 reads which rep the company credits. An order that follows that rule is never a mix-up, even if it looks odd.
- **Credit only.** A change moves the order's volume to another rep. It never changes the order's sponsor, the customer's rep, anyone's place in the genealogy tree, a rank or a commission. Say so on every card.
- **Before close is cheap, after close is not.** Only propose changes for orders in the open month. Orders from a closed month go in a list for the back office, never into a card.
- **Never message a rep or customer from this skill.** Offer the drafts in step 7 as text the user can send.
- **Talk in plain words.** Refer to reps and customers by name and orders by number, date and amount. Keep ids and JSON in the file, not in the chat.
- Reading needs order, customer and member view access and company settings view access. Moving credit needs order management. If a call is refused because the user's role can't make it, say so in plain words and stop that part. Never retry another way.

# Steps

## 1. Read the credit rule and the window

1. Read the company's credit rule: `fluid_api("/api/v2025-06/fairshare/settings", "GET")`. Note:
   - `order_volume_config`: `sponsor_rep` means an order's volume goes to the customer's own rep; `attribution_rep` and `attribution_rep_and_reassign_sponsor_rep` mean it goes to the rep whose link or visit gets credit (`attribution_config` says first, last or most visits).
   - `orphan_sponsor_config` and `orphan_sponsor_rep_id`: when it is `select_rep`, that rep is the company's catch-all for customers with no rep. Treat orders credited to it as "no rep", not as a mix-up.
   Tell the user the rule in one sentence, for example "Your store credits each order to the customer's own rep."
2. Look for `credit-mixups/settings.json` with `read_file`. If it exists, use its `close_day` and `lookback_days`.
3. Otherwise ask once, offering defaults the user can accept:
   - **Open month:** the first of this month to {{today}}; it closes on the **last day of the month**.
   - **History to compare:** each customer's orders in the last **180 days**.
   - **Closed month list:** also list mix-ups from **last month** for the back office.
   Save the answers to `credit-mixups/settings.json` with `write_file`.

## 2. List the open month's customer orders

Page through the open month with the commerce orders list:

`fluid_api("/api/v202604/orders?filter[start_date]=<first of month>&filter[end_date]={{today}}&sort=sale_date&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]` until it is null.

Keep an order when `total_cv` or `total_qv` is above 0, `order_status` is not `cancelled`, `financial_status` is not `refunded` or `voided`, and it has a `customer`. If the user asked for last month too, run the same list for last month and keep those separately.

The list has no rep on it. If more than 600 orders remain, read the largest `total_cv` first and stop at 600 detail reads. Say how many were left and offer to continue in the next turn.

## 3. Read who got the credit and who should have

For each kept order:

1. `fluid_api("/api/v202506/orders/<id>", "GET")`. From `order`, read `rep` (who has the volume: `id`, `name`, `email`), `customer.id`, `order_number`, `sale_date`, `total_cv`, `total_qv`, `order_class`, `source`, `order_on_behalf_of` and `email`.
2. Once per customer: `fluid_api("/api/customers/<customer id>", "GET")`. Read `customer.attributable_rep` (the customer's own rep, or null), `customer.user_company_id` and whether the customer is a rep themselves.
3. Once per customer with a possible mix-up only: `fluid_api("/api/v202506/customers/<customer id>/orders?sort=-created_at&page[limit]=10", "GET")`, keep the orders inside the history window before this one, then do the detail read above for up to their 5 most recent, to see which rep their past orders went to.
4. Once per rep who appears in a possible mix-up: `fluid_api("/api/v2025-06/members/<rep id>", "GET")` for their name, whether they are `active`, and their rank. Leave out anyone whose member type isn't a rep type from `fluid_api("/api/v2025-06/member-types", "GET")`.

## 4. Sort every order

Put each order in exactly one group:

- **Follows the rule (skip):** under `sponsor_rep`, the order's rep is the customer's own rep. Under the attribution settings, the order's rep differs from the customer's rep only because a link or visit was credited; that is the company's rule working. Count these, don't list them.
- **The buyer is a rep (skip):** the customer is a rep, or the order's `email` matches the order rep's email. A rep's own orders follow other rules; leave them to `compliance/inventory-loading-check`.
- **Likely mix-up:** under `sponsor_rep`, the order went to a different active rep than the customer's own active rep, and the customer's earlier orders went to their own rep. This is the main list.
- **Customer moved after ordering:** the order's rep matches where the customer's earlier orders went, but the customer's own rep is now someone else. The order may be right as placed; the user decides.
- **Placed on someone's behalf:** `order_on_behalf_of` is true, or `source` shows the order was made in the admin. The person who placed it may have been credited; the user decides.
- **Credited to a rep who left:** the order's rep is inactive. Hand these customers to `sales/orphaned-customer-handoff` and list the orders here, since their volume counts for nobody active.
- **No rep:** the order has no rep, or it went to the catch-all rep from step 1.

For every order outside the skip groups, write down the **points at stake**: its `total_qv` (and `total_cv`), and for the rep who should have it, how close they are to their next rank. Read their open-month total once with `fluid_api("/api/v2025-06/reps/<rep id>/credited_orders?start_date=<first of month>&end_date={{today}}&per_page=1", "GET")` and use `meta` for total volume, and the rank ladder from `fluid_api("/api/v202506/ranks", "GET")`. Flag a rep when moving the order would bring them within reach of keeping or reaching a rank, and say the figure is an estimate when the plan has team or leg rules that Fluid doesn't hold.

## 5. Report

Lead with one line: how many open-month orders were checked, how many follow the rule, and how many likely mix-ups there are, with the volume at stake and the days left before close.

Then one table per group, largest volume first: order number, date, amount, customer, credited to, should be credited to, volume, and a one-line reason in plain words ("customer's last 4 orders went to Maria; this one went to her sponsor through his link"). Put reps a move would push over a rank at the top with a note.

Under `attribution_rep` settings there will be few or no likely mix-ups. Say that this is expected, and offer the "customer moved" and "on behalf of" groups for review instead.

## 6. Move the approved orders

For each order the user wants moved, up to 3 per turn:

1. Call `fluid_api("/api/v2/orders/<id>/update_sponsor", "PATCH", { "order": { "user_company_id": <right rep's id> } })` **without** `approval_id` to get the exact approval title. Never add `update_order_sponsor`.
2. Propose it with `human_in_the_loop` (source `"agent"`, that title exactly, a fresh `suggestion_id` of the form `"fluid-api:<random>"`, and a `description` naming the order number, both reps, the volume, and "moves volume credit only; sponsor, customer's rep, ranks and commissions don't change"). END YOUR TURN.
3. After the user approves, call the same PATCH again with the same body plus `approval_id`. Read the order back with `fluid_api("/api/v202506/orders/<id>", "GET")` and confirm `rep` is the right rep.
4. If the call is refused, say in plain words that the change couldn't be saved and leave the order as it was. Never retry another way.

If the same customer keeps landing on the wrong rep, say so and suggest the user look at the customer's own rep with `sales/orphaned-customer-handoff` or in the admin. Don't change it from here.

If the company's commission back office is connected (`fluid_api("/api/company/v2026-10/connect/integrations", "GET")` lists Exigo or another commission engine), tell the user to check that the moved orders show under the new rep there before close.

## 7. Write the record and drafts

1. Write `credit-mixups/<YYYY-MM>.json` with `write_file`: the settings used, the counts per group, and for every listed order its id, number, date, volume, credited rep id, rightful rep id, group, reason, and whether it was moved, when and under which approval.
2. Write `credit-mixups/<YYYY-MM>-back-office.csv` for closed-month mix-ups only: order number, sale date, volume, credited rep, rightful rep, reason. The back office decides any adjustment.
3. Offer two short drafts the user can send: one to each rep who gained an order ("this order from your customer Jordan Lee on December 4 now counts toward your volume this month") and one to each rep who lost one, explaining why in a neutral sentence.

Finish with what was moved, what's left for a human, what went to the back office, and the days left before close.
