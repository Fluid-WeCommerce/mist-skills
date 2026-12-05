---
name: Sales change breakdown
description: Explain why sales moved between two periods — which markets, which customers, autoship or one-time, more orders or bigger ones, which products and promotions — with each cause's share of the change and a note on what is noise.
icon: activity
---

# Goal

Answer "why did sales go up or down?" for {{company.name}} with numbers instead of guesses: compare a period with the one before it (or the same period last year), split the change into its causes, say how much of it each cause explains, and separate a real shift from a one-off.

In direct sales and social selling, a sales dip is rarely one thing. A promotion ending, a market slowing, a wave of autoship cancellations, reps buying less for themselves at month end, one very large order last week, a refund batch: each looks the same on a dashboard total and each needs a different owner and fix. This skill does the breakdown a head of analytics would do by hand.

At the end the user has:

1. One sentence: how much sales moved, and the one or two causes that explain most of it.
2. A bridge from the earlier period's sales to the later one's: how much each cause added or took away.
3. Breakdowns by country, order type, new and returning customers, AI shopping agents, products and discount codes, each with its share of the change.
4. A note on what is noise: one-off orders, missing days, refunds and anything that couldn't be read.
5. A dated record in the project, so the next run can compare.

# Rules

- **Read-only.** This skill changes no orders, prices, discounts or settings.
- **Talk in plain words.** Name countries, products and codes. Don't show ids, paths or JSON in the chat. Refer to customers by order number, never by name or email.
- **One currency at a time.** Totals use each order's amount in the company's base currency (`amount_in_base`). Refunds are kept per currency and never added across currencies.
- **Same definition both sides.** Both periods are read with exactly the same filters, time zone and exclusions. Say what was excluded.
- **Fact versus cause.** The splits are read from the records. Which split *caused* the change is a judgement; say how sure you are and why.
- **Small numbers.** Below about 30 orders in a group, show counts, not percentages, and don't call it a trend.
- If a read is refused or answers nothing, say in plain words which part you couldn't check and carry on with the rest.

# Steps

## 1. Pick the periods

1. Look for `sales-change/` in the active project with `list_dir`. If there is an earlier run, read the newest file with `read_file` and reuse its time zone, exclusions and the user's usual comparison.
2. Ask in a `steps` panel, prefilled from the last run:
   - **Period:** last week (default), last month, month to date, or custom dates.
   - **Compare with:** the period just before it (default), or the same period last year. For month to date, compare the same number of days.
   - **Time zone:** the company's reporting time zone. Default to the last run's, or ask.
   - **Leave out (optional):** test or internal orders the user can name (an email domain, a customer, an order number range). Sample orders are always left out.
   - **Known events (optional):** promotions, launches, price changes, holidays or outages in either period, with dates.
3. Work out both date ranges yourself (there is no token for "last week"). Call the earlier one **A** and the later one **B**. If they have a different number of days, compare daily averages and say so.

## 2. Headline totals

For each period, call `fluid_api("/api/v202506/orders/stats?start_date=<start>&end_date=<end>&timezone=<tz>&status=completed", "GET")` and read `stats.total_count`, `stats.total_amount_base`, `stats.average_amount_base` and `stats.total_cv`. Add `refresh=true` for a period that ends today.

Then call it once more per order type (`type=customer_order`, `member_order`, `enrollment_order`, `autoship_order`, `sample_order`) for each period. Sales for the rest of the skill = all completed orders minus `sample_order`.

If B is within 2% of A and no order type moved more than 10%, say sales held steady, show the table, and stop unless the user wants the full breakdown.

## 3. Read the orders

1. List the company's countries with `fluid_api("/api/v202604/analytics/dashboard/countries", "GET")`. If it answers nothing, use `fluid_api("/api/settings/company_countries", "GET")`.
2. For each period and each country, page `fluid_api("/api/v202604/orders?filter[status]=completed&filter[start_date]=<start>&filter[end_date]=<end>&filter[timezone]=<tz>&filter[country_isos]=<ISO>&page[limit]=100", "GET")`, passing `meta.pagination.next_cursor` back as `page[cursor]` until it is empty. Tag each order with that country.
3. For every order keep: `order_number`, `sale_date` (or `created_at`), `order_class`, `amount_in_base`, `items_count`, `quantity_count`, `customer.id`, whether `subscription` is set, and `agent.name` when present. Drop `sample_order` and anything the user asked to leave out.
4. Check completeness: for each period, compare your order count with `fluid_api("/api/v202604/orders/count?filter[status]=completed&filter[start_date]=<start>&filter[end_date]=<end>&filter[timezone]=<tz>", "GET")` → `total_count`. The difference is orders with no country; report it as its own line. If `total_count` comes back null, say the check timed out.
5. If either period has more than about 5,000 orders, tell the user, skip the per-order pass, and build steps 4 to 6 from the `orders/stats` calls in step 2 plus one `orders/count` per country; skip step 7.

## 4. Data checks before any conclusion

- **Missing days:** any day in either period with no orders at all, or a country with orders every day except one. A missing day usually means a recording problem, not a sales problem; say so and hand it to the user's tech team.
- **One-off orders:** any single order above five times the period's average order. Show the order number and amount, and show the change with and without them.
- **Refunds:** page `fluid_api("/api/v202506/transactions?payment_action=refund&status=success&page=<n>", "GET")` (newest first) until `created_at` is older than A's start. Total refunds per period and currency. Sales here are before refunds; a refund batch in B explains a drop in net sales, not in orders.
- **Known events:** line up the user's events with the days where B differs most from A.

## 5. The bridge

Split the change in sales (B − A) four ways, each adding up to the whole:

1. **Orders versus order size:** (orders B − orders A) × average order A is the part from *how many* orders; (average order B − average order A) × orders B is the part from *how big* they were.
2. **Order type:** the change in autoship, customer one-time, rep (`member_order`) and enrollment-kit sales. In direct selling these move for different reasons: autoship falls with cancellations and failed payments, rep orders with month-end qualifying, enrollment kits with recruiting.
3. **Country:** the change per country, and the orders with no country.
4. **New versus returning customers:** a customer is **new** in a period when they have no completed order before its start. For each distinct `customer.id` in that period, call `fluid_api("/api/v202604/orders/count?filter[customer_id]=<id>&filter[status]=completed&filter[end_date]=<day before the period starts>", "GET")`; 0 means new. Above 400 distinct customers in a period, check a random 400, scale the result up, and label it an estimate. Orders with no customer count as "unknown".

For each split, show A, B, the change, and the change as a share of the total change. A share above 100% means that part moved further than the total and something else pulled the other way; say so.

Also show **AI shopping agents**: orders and sales where `agent` was set, in A and B.

## 6. Products and promotions

1. Choose the orders to open: all of them when a period has 300 or fewer, otherwise a random 300 per period (label everything from it as estimated from a sample).
2. For each, `fluid_api("/api/v202506/orders/<id>", "GET")` and read `items` (`title`, `sku`, `quantity`, `total`), `discount_in_base` and `discount_codes`.
3. **Products:** sales per product in A and B (scaled to the period if sampled). List the five products that gained most and the five that lost most, with their share of the change. Flag a product that had sales in A and none in B: it may have sold out, been retired or lost a price.
4. **Discounts:** discount as a share of sales in A and B, and the codes used most in each. A code that drove A and ended before B is a common cause of a dip; say so when its lost sales match the drop.

## 7. Traffic (when the periods fit)

When A and B are each the last 30 days and the 30 before, read `fluid_api("/api/v202604/analytics/dashboard/channel_economics", "GET")` for sales, visitors and sales per visitor by channel against the previous 30 days. Otherwise, when B is the last 7 or 30 days, read `fluid_api("/api/analytics/traffic/sources?period=last_7_days", "GET")` or `period=last_30_days` for B's visitors by source as context only, and say there is no matching figure for A.

Use it to say whether a change came from fewer visitors or from fewer of them buying.

## 8. Report

Lead with one sentence that names the size of the change and its main cause. For example: "Sales last week were $18,400 (8%) below the week before, and almost all of it was fewer one-time customer orders in the US after the SPRING20 code ended on Sunday; autoship and rep orders were normal."

Then show, in this order:

1. **Headline:** sales, orders, average order and CV for A and B, with the change.
2. **The bridge:** orders versus order size, then the biggest movers across order type, country and new versus returning, each with its amount and share of the change.
3. **Products and discount codes** that moved most.
4. **What is noise:** one-off orders, missing days, refunds, orders with no country, and anything estimated from a sample.
5. **What you couldn't read**, in one line, if anything.

Close with one recommendation and who should act on it, grounded in the numbers. For example: "This is the promotion's lift ending, not a new problem; check again next week before changing anything," or "Autoship sales fell 12% with flat customer counts, so look at failed renewals and cancellations first."

## 9. Save the record

Write `sales-change/sales-change-{{today}}.md` with `write_file`: both periods, the time zone, exclusions, events, the headline table, the bridge, the top movers and the conclusion. The next run reads it in step 1.

# Notes

- **Sale date, not created date.** Orders are filtered by their effective sale date in the chosen time zone. A different time zone moves orders across the period edge, so keep the same one run to run.
- **Order type comes from Fluid.** `order_class` says whether an order is a customer, rep, enrollment, autoship or sample order. If the company records rep purchases as customer orders, the type split understates rep buying; mention it when rep orders are near zero.
- **Sales before refunds.** Completed-order totals don't net out later refunds. Step 4 shows refunds next to them.
- **Bundles.** When a bundle is sold as one line, its products don't show separately in step 6.
