---
name: Holiday order cutoffs
description: Work out the last day customers and reps can order in each market and still get it by a holiday, from each warehouse's real handling time, its current backlog and the carriers' published deadlines, then hand over a dated cutoff calendar and ready-to-post wording for the storefront, the field and customers.
icon: calendar-clock
---

# Goal

Give {{company.name}}, as of {{today}}, an honest **order-by date** for each market and shipping speed before a gift holiday (Christmas, Mother's Day, Valentine's Day, Lunar New Year or any date the user names), and the words to tell people.

Carriers publish their "ship by" deadlines, but those are the last day a parcel can be **handed to the carrier**. A customer's order still has to be picked, packed and shipped first, and in a holiday week a warehouse is slower than usual and has a backlog. Social-selling companies feel this twice. Reps make the promise to their customers in person, so a wrong date costs the rep's trust as well as the company's. And reps keep selling through the last week, so they need the date early enough to plan their posts. This skill takes the carrier deadline, subtracts each warehouse's measured handling time and the days its current backlog adds, and gives one date per market and speed that the company can keep.

At the end the user has:

1. A cutoff table: each market, the warehouse that serves it, each carrier service, the carrier deadline, the handling days used, and the **order-by date**.
2. A risk list: warehouses whose backlog or slow handling eats the margin, and gift best sellers short on stock before the cutoff.
3. Ready-to-post wording, approved by the user, for a storefront banner, a field announcement and a customer email or text, per market and language.
4. A dated record in the project, so next year's run, or the next holiday, starts from these numbers.

# Rules

- **Read-only in Fluid.** This skill doesn't change shipping settings, warehouses, orders or the storefront, and it sends nothing. It writes files in the project and wording for the user to post.
- **Only dates you can source.** Every carrier deadline comes from the carrier's own page, fetched this run, or from the user. Never guess one. If a carrier page can't be read, ask the user for the date or mark that service "no published date".
- **Round toward safety.** Handling time uses the slow end (the 90th percentile), never the average. Every date counts business days, skipping weekends and the warehouse's closed days.
- **Promise less than the carrier.** The order-by date is a target the company can keep, not the latest possible day. Say plainly that carrier dates are not guarantees.
- **Talk in plain words.** Name markets, warehouses, carriers and products. Don't show ids, paths or JSON in the chat.
- If a read is refused or a feature is off, say in plain words which part you couldn't check and carry on with the rest.

# Steps

## 1. Load the last run and ask what's needed

1. Look for `holiday-cutoffs/` in the active project with `list_dir`. If there is an earlier run, read the newest with `read_file` and keep its handling days, closed days and carrier services.
2. Ask the user in a `steps` panel, prefilled from the last run if there is one:
   - **Holiday and delivery date:** for example "Christmas: delivered by 24 December". Default to the next of Christmas or Valentine's Day.
   - **Markets:** every market the company sells in (default) or a list.
   - **Warehouse closed days:** holidays and shutdowns between today and the delivery date, per warehouse. Default: weekends plus the national holidays the user names.
   - **Carriers and services offered:** the services the company uses per market (for example USPS Ground Advantage, UPS 2nd Day Air, Canada Post Expedited). If they aren't sure, step 3 lists the carriers seen on recent shipments.
   - **Same-day cutoff time:** the hour after which an order counts as the next business day. Default 12:00 in the warehouse's time zone.

## 2. Markets and their warehouses

1. `fluid_api("/api/company/v2026-10/markets", "GET")` for each market, its countries and currencies. If it is refused, use `fluid_api("/api/settings/company_countries", "GET")` and treat each country as its own market.
2. `fluid_api("/api/company/v2026-10/warehouses/routing-summary", "GET")` for each warehouse's name, whether it is active and sellable, and the countries it serves. If it answers 404, call `fluid_api("/api/settings/warehouses", "GET")` for the warehouse list, then learn which warehouse ships each country from the orders in step 3.
3. Flag any market with no active, sellable warehouse. It gets no cutoff date, only a "can't ship" line in the risk list.

## 3. Measure real handling time per warehouse

1. Set `<start>` to 42 days before {{today}}. Work it out yourself; there is no token for it. Call `fluid_api("/api/v202506/orders?start_date=<start>&end_date={{today}}&page[limit]=100", "GET")` and follow `meta.pagination.next_cursor` as `page[cursor]` until it is empty.
2. Keep paid orders whose `fulfillment_status` is `fulfilled` or partly fulfilled, with their `sale_date` (or `created_at`), `warehouse_id` and `country`. Take up to 150 of the most recent per warehouse; more adds little.
3. For each kept order, `fluid_api("/api/order_fulfillments?order_id=<id>", "GET")`. The first fulfillment's `created_at` is when it shipped. Keep the carrier from `tracking_informations[].shipping_carrier`.
4. **Handling days** per order = business days from the sale (moved to the next business day when it came in after the same-day cutoff time) to the first fulfillment. Skip the warehouse's closed days.
5. Per warehouse, report the median and the 90th percentile of handling days, how many orders it is based on, and the carriers it used and their share. Use the 90th percentile, rounded up, in step 5. With fewer than 20 orders, say the number is thin and use the larger of the measured value and 3 days.
6. If a warehouse's last two weeks are slower than the four weeks before, use the last two weeks and say so: holiday volume is already showing.

## 4. Today's backlog

1. `fluid_api("/api/v202506/orders?status=awaiting_shipment&page[limit]=100", "GET")`, following the cursor. Keep paid orders that aren't fulfilled, and count them per warehouse.
2. From step 3, compute each warehouse's **shipping pace**: fulfilled orders per business day over the last 14 days.
3. **Backlog days** = unshipped orders ÷ shipping pace, rounded up. If backlog days exceed 2, the warehouse is behind; add the days over 2 to its handling days in step 5 and put it in the risk list.

## 5. Carrier deadlines and the order-by date

1. For each carrier and service in use, `web_fetch` the carrier's own holiday shipping page (for example the USPS, UPS, FedEx, DHL, Canada Post, Royal Mail or Australia Post holiday dates page) and read the last day to ship for delivery by the holiday, for domestic shipping and for each destination country you need. Record the page and the date you read it. If the page doesn't list the service, or can't be read, ask the user for the date in one `steps` panel for every missing service at once.
2. For each market, warehouse and service:
   - **Carrier deadline:** the last ship date from the carrier page.
   - **Handling days used:** the 90th percentile from step 3 plus any backlog days from step 4.
   - **Order-by date** = the carrier deadline minus the handling days used, in business days, skipping the warehouse's closed days. If the result is before {{today}}, mark the service "too late" for this holiday.
   - **Margin:** business days between the order-by date and today.
3. For a carrier whose ground deadline depends on the route (for example UPS or FedEx Ground), use the latest deadline that covers the farthest destination the warehouse serves in that market, not the nearest one, and say so.
4. Show the cutoff table to the user, grouped by market. Lead with the earliest order-by date for standard shipping, because that is the date most people will hear.

## 6. Gift best sellers and stock

1. `fluid_api("/api/v202604/analytics/dashboard/best_sellers", "GET")` for this month's best sellers. If it is refused, rank products by units in the step 3 orders instead, using `fluid_api("/api/v202506/orders/<id>", "GET")` for each order's items, and say so.
2. For the top 20, `fluid_api("/api/inventory_levels?variant_ids=<ids>", "GET")` for available units per warehouse.
3. Divide each one's available units by its daily units over the last 14 days. Flag any best seller that runs out in a warehouse before the order-by date. Customers who order it after that date won't get it in time whatever the carrier does. Suggest the user runs `operations/autoship-stock-runway` (with `run_skill`) for a full stock forecast.

## 7. Write the wording

Draft, per market and in each language the market's storefront uses:

- **Storefront banner** (one line): "Order by <weekday, date> for delivery by <holiday> with <service>. Express until <date>."
- **Field announcement** (short, for the company's rep channel): the dates per market and speed, a reminder that carrier dates are not guarantees, and what reps should tell customers after the cutoff (choose faster shipping, or send a gift message or card).
- **Customer email or text** (short, transactional in tone, with no claims): the order-by dates and a link to the shop.

Show every draft in one `steps` panel for the user to edit and approve. Keep only the approved versions. Don't post or send anything. Field Communications Lead or the user's team posts them. If the company runs Mist bots, mention that the field announcement is ready for its field communications owner.

## 8. Save the record

Write `holiday-cutoffs/<holiday>-{{today}}.md` with `write_file`:

- Date, company, who ran it ({{user.name}}, {{user.email}}), the holiday and delivery date.
- Per warehouse: median and 90th-percentile handling days, the number of orders behind them, carriers seen, today's backlog and backlog days, and closed days used.
- The cutoff table with every carrier deadline, its source page and the date it was read.
- The risk list: behind warehouses, markets with no warehouse, services already too late, best sellers that run out before the cutoff.
- The approved wording, per market and language.
- A re-check date: 5 business days before the earliest order-by date. Running the skill again then catches a backlog that has grown.

End with the path to the record, the single earliest order-by date the company should announce now, and one line on what would buy the most margin, such as adding a shift at the slowest warehouse or moving a market's standard shipping to a faster service for the holiday week.
