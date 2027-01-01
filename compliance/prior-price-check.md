---
name: Prior price check
description: Find every struck-through price and live sale in India and the EU, work out what each item was actually offered at in the 30 days before, flag "was" prices that can't be backed up, and clear only the ones you approve.
icon: tag
---

# Goal

Check {{company.name}}'s sale claims in markets that say what a "was" price must be, as of {{today}}.

- **India**, from 1 January 2027: when a price cut is announced, show the reduced price and the **prior price**, the lowest price the item was offered at in the 30 days before the announcement (Consumer Protection (E-Commerce) Amendment Rules, 2026, G.S.R. 789(E)).
- **EU**: the Price Indication Directive, as amended by Directive (EU) 2019/2161, has a similar 30-day rule. Member states differ on perishables and step-by-step markdowns.

This is a check, not legal advice. Say so once in the report, and don't call any price unlawful. Say it is "not backed by what we can see".

Read-only until Step 5. Never invent a past price. If the evidence isn't there, the answer is "unknown".

# Step 1 — Which markets

1. `fluid_api("/api/company/v2026-10/markets", "GET")` lists markets, countries and currencies. If it is refused, use `fluid_api("/api/settings/company_countries", "GET")`.
2. Keep India and EU member states. If the store sells in none of them, say so and stop.
3. Ask in a `steps` panel which of these markets to check (default: all of them), and the date each live sale was first announced, if the user knows it.

# Step 2 — Collect what is announced now

1. **Struck-through prices.** List active products with `fluid_api("/api/v202604/company/products?filter[status]=active&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]`. Read prices for up to 50 ids at a time: `fluid_api("/api/v2025-06/prices?product_ids[]=<id>&product_ids[]=<id>…&page[limit]=100", "GET")`. Keep every row whose `country_codes` include a checked country and whose `one_time.compare_at_price` is above `one_time.price`.
2. If the grid is refused, read `fluid_api("/api/v202604/company/products/<id>", "GET")` per product and use each country's price and compare price.
3. **Sales set as discounts.** `fluid_api("/api/v2025-06/discounts?per_page=100&page=1", "GET")`, page by page. Do not filter on `active`: ended discounts are evidence for Step 3. Keep each one's `automatic`, `price_discount_type`, amount or percent, `applicable_for`, product and collection ids, country and customer filters, and start and end dates. An automatic discount that any shopper gets is an announced price cut. For a code, ask whether it was advertised as a sale.
4. Skip member, wholesale and rep-only price types unless their lower price is shown to the public as a markdown.

# Step 3 — Work out the prior price

For each item and market, the window is the 30 days before the announcement date. If the user didn't give a date, use the discount's start date. For a struck-through price with no known date, use the last 30 days and mark the row "announcement date assumed".

Gather every price the item was offered at inside that window:

1. **Orders.** `fluid_api("/api/v202506/orders?status=completed&country_isos[]=<ISO>&start_date=<window start>&end_date=<window end>&page[limit]=100", "GET")`, paged by cursor. Read `GET /api/v202506/orders/<id>` for the lines. Check `order.country.iso` on the first few; if the country filter didn't apply, filter on it yourself. A line's unit price paid is `price` less `discount_amount` divided by `quantity`. Confirm which of `price` and `discount_amount` are per unit or per line on one order whose total you can add up. Leave out refunds to zero, free gifts, points-only lines and staff or test orders. Above 1,000 orders per market, sample and say so.
2. **Past discounts** from Step 2 that ran inside the window and applied to the item.
3. **Saved snapshots** from earlier runs of this skill (`compliance/prior-price/*.json` in the active project).

The **lowest price seen** is the smallest of those and the pre-sale list price, where known. An order proves the price was offered. No order does not prove it wasn't: Fluid's API has no price history, so a lower price that nobody bought at, and that no discount or snapshot records, cannot be seen. Ask the user whether they know of one.

# Step 4 — Report

Lead with one sentence: how many announced price cuts you checked in which markets, and how many are not backed.

| Verdict | When |
|---|---|
| **Not backed** | The struck-through price is above the lowest price seen in the window |
| **No evidence** | Nothing in the window shows what the item was offered at |
| **Missing prior price** | A discount lowers the price but no "was" price is shown with it |
| **Consistent** | The struck-through price equals the lowest price seen |

Table columns: product, market, current price, shown "was" price, lowest price seen and where it came from (order number, discount name or snapshot date), announcement date (marked if assumed), verdict and the proposed change. Sort Not backed first, then by 30-day revenue.

Open two or three of the flagged product pages with `fluid_api("/api/v202604/company/products/<id>", "GET")`, take each product's public URL, and look at the page for that country. Report what a shopper actually sees, since a theme can add its own "was" text or "% off" badge that no price field holds.

# Step 5 — Approved fixes, one at a time

For each **Not backed** or **No evidence** row, offer to clear the struck-through price, or to set it to the lowest price seen if that is still above the current price. Gate each with `human_in_the_loop` (title `Change <product> "was" price in <market>`).

`fluid_api("/api/v2025-06/prices", "PATCH", {"cells": [{"variant_id": …, "market_id": "…", "currency_code": "…", "pricing_tier_id": "…", "purchase_type": "one_time", "compare_at_price": null}]})`

Take the ids from the row you read. The batch is all-or-nothing: if a cell is refused, show the reason and don't retry blindly. Read it back with `fluid_api("/api/v2025-06/products/<product_id>/prices", "GET")`.

Never change a selling price. Never create, edit or switch off a discount: list what needs changing and leave it to the user. A theme that shows a discount without a prior price needs a theme change, so name the page and template and offer it as separate work.

# Step 6 — Save the snapshot

Write `compliance/prior-price/{{today}}.json` in the active project with every checked item's market, current price, "was" price and running discounts, plus a short `{{today}}.md` with the table and what changed. Tell the user that running this weekly, and before every sale, builds the price history that the next check needs.

# Gotchas

- Prices are decimal strings in the row's own currency. Compare numerically and never across currencies.
- Rows are sparse. No row means unpriced, not zero.
- Autoship prices are a standing offer, not a sale. Check them only if the page presents the autoship price as a limited-time cut.
- Brands selling on their own sites may also be covered in India. Which duties apply to the company is a question for counsel.
