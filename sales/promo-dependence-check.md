---
name: Promo dependence check
description: Show how much of the last 90 days of revenue landed inside discount windows versus outside them, so you know whether shoppers and AI assistants are being trained to wait for the next sale.
icon: percent
---

# Goal

Answer one question for {{company.name}}: if a shopper (or an AI shopping assistant advising one) waits for the next discount, how much does it cost? Compare order volume and average order value inside discount windows with the weeks outside them, and say whether an always-on offer would be safer than the event calendar.

This skill only reads. It changes no discount, product or order.

# Steps

1. Call `fluid_api("/api/v2025-06/discounts?per_page=100&sorted_by=created_at_desc", "GET")`. The endpoint is page-numbered: increment `page` while `meta.pagination.total_pages` is greater than the current page. For each discount keep `code`, `automatic`, `price_discount_type`, `price_discount_percent` or `price_discount_amount`, `start_date`, `end_date` and `total_usage`. Drop discounts with no `start_date`. Treat a discount with no `end_date` that is still active as running through today.
2. Keep only discounts whose window overlaps the last 90 days. If there are none, stop and report plainly that no discount ran in the window; there is no dependence to measure.
3. Merge overlapping windows into a single list of **promo days** (any calendar day on which at least one kept discount was live). Every other day in the 90 days is a **full-price day**.
4. Call `fluid_api("/api/v202506/orders?status=completed&start_date={{ninety_days_ago}}&end_date={{today}}&page[limit]=100", "GET")` and follow `meta.pagination.next_cursor` through `page[cursor]` until it is empty. For each order read `created_at` and `amount` (fall back to `amount_in_base`). If the window has zero completed orders, `meta.pagination` comes back as `{}`: stop and say there were no completed orders instead of rendering the rest.
5. Put each order on its calendar day (in the company's timezone if the company record has one, otherwise UTC) and total, for promo days and for full-price days: number of days, orders, revenue, orders per day, and average order value.
6. Look at the seam. For each promo window longer than one day, compare orders per day in the 7 days before it starts with the 7 days before that. A drop of more than 25% in the week before a window opens suggests shoppers are holding purchases for the sale. Report only windows with at least 20 orders in the comparison weeks; smaller samples are noise.
7. Render three things:
   - A two-row table: promo days versus full-price days, with days, orders, revenue, orders per day, AOV.
   - The list of discounts that carried the promo days, sorted by `total_usage` descending, with depth.
   - The pre-window dip table from step 6, or one line saying no window had enough orders to judge.
8. Close with ONE recommendation grounded in the numbers, in plain words:
   - promo days produce more than 2x the orders per day of full-price days and a dip shows before windows: "buying is clustering around sales; test one always-on offer (first-order or bundle) to take the edge off waiting",
   - promo days look much like full-price days: "discounts are not moving volume; check `/api/v2025-06/discounts` for steep codes before the next event",
   - otherwise: "no strong dependence on discount windows this quarter".
   Offer to draft the offer copy, but do not create or edit any discount unless the user asks.
