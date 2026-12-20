---
name: Commission cutoff sync check
description: Before a commission period closes, check day by day that every Fluid order and customer reached the connected back office (Exigo, Pillars, ByDesign, InfoTrax), price what is missing in each currency, find the unmatched products or settings holding orders back, and give a clear go or no-go for the run.
icon: git-compare-arrows
---

# Goal

Before {{company.name}}'s next commission run, confirm the back office that calculates commissions holds every order and customer Fluid recorded for the period. Commissions are calculated in the connected back office, not in Fluid. An order that never synced isn't refunded or cancelled. It is simply missing, so the rep isn't paid for it, and nothing shows an error until reps call on payday. This skill counts both sides for each day, lists what is on one side only, works out why, and ends with one answer: **go**, **go with known gaps**, or **hold the run**.

This skill **only reads**. It writes one file in the active project: a report for this period with the missing orders. It never creates, edits or re-sends orders, members or customers, and it never changes a mapping unless the user approves each one.

# Rules

- **Read-only by default.** Make no `fluid_api` writes. Use `run_cli` only for the read commands named below. Run `fluid connect map` only in step 6, and only for mappings the user approved one by one in a `human_in_the_loop` card.
- **Count both sides.** Never call the systems matched because a connection's status says it's healthy. Matching means the reconciliation shows nothing on one side only for the same window.
- **Leave out records still in flight.** Reconciliation windows must end at least 30 minutes ago. If the cutoff is later than that, say the last half hour will be checked on a re-run.
- **One currency per total.** Totals come back per currency in minor units (cents). Divide by 100, or by the currency's own minor unit (none for JPY or KRW), and never add currencies together.
- **Plain words in chat.** Use order numbers, dates, countries and money. Keep ids and raw counts in the file.

# Steps

## 1. Find the connection and the period

1. `fluid_api("/api/company/v2026-10/connect/integrations", "GET")`. Each entry has a `uuid`, a `name` and a `platform` (such as `exigo`). If there are none, stop and say there is no back office connected for Fluid to check against. If there is more than one, ask which one runs commissions with a `steps` choice.
2. If the entry's `reachable` is false, stop. Say Fluid has no address set up for this connection yet, so it can't be checked.
3. The **period** is what the user named. Otherwise ask for the cutoff date and time with `steps`, and default the start to the day after the previous cutoff. If you have no previous cutoff either, use the first day of the current month. Work in UTC, and show local dates in chat.
4. The **check end** is the earlier of the cutoff and 30 minutes ago.

## 2. Read sync health

1. `fluid_api("/api/company/v2026-10/connect/integrations/<uuid>/status?range=7d", "GET")`. From `stats.range_window` and `failure_categories`, note:
   - syncs, failures, and the success rate with its `tier` band
   - records held for review, quarantined, skipped and waiting
   - when the last sync finished
   - the top failure groups: record type, direction, kind, whether a person can act on it, and oldest and newest
2. `fluid_api("/api/company/v2026-10/health/connect", "GET")` for the stored state and findings (for example a stalled sync, quarantined records or an unreachable back office).
3. If the last sync finished more than 2 hours ago during the period, or the back office is unreachable, lead the report with that. Every count below would then grow.

## 3. Match orders and customers, one day at a time

Reconciliation covers at most 24 hours, so split the period into UTC days ending at the check end. For each day:

1. `fluid_api("/api/company/v2026-10/connect/integrations/<uuid>/provider/orders/reconciliation?since=<day start>&until=<day end>", "GET")`. Note:
   - `provider_count`, `matched`, `missing_in_fluid` and `missing_in_provider`
   - `missing_in_provider_skipped`, which says why that side wasn't computed
   - `truncated`. If it is true, split that day into two 12-hour windows and read again.
2. The same call for `provider/customers/reconciliation`, which covers reps and customers.
3. If either call answers 409 `entity_not_synced`, the connection doesn't carry that record type. Note that once and skip it.
4. For each day with anything missing, read again with `&include=ids`, and follow `ids.next_page` through every page. Keep `missing_in_provider` (Fluid's ids for records the back office lacks) and `missing_in_fluid` (back-office ids for records Fluid lacks).

Then read the whole period's totals in one call, since totals allow up to 31 days:

`fluid_api("/api/company/v2026-10/connect/integrations/<uuid>/provider/orders/totals?since=<period start>&until=<check end>", "GET")`. It returns the back office's `count` and per-currency `amounts` (`sum_cents`) next to Fluid's own under `fluid`. If it answers 501, the back office can't report totals yet. Say so and rely on the matching.

## 4. Price and describe what's missing

For each id in `missing_in_provider`, up to 300 (biggest first once you know the amounts):

1. `fluid_api("/api/v202604/orders?search=<id>&page[limit]=5", "GET")`. Keep the row whose `external_id` equals the id exactly.
2. Note its order number, sale date, country, currency, total, status, financial status, `total_cv`, `total_qv`, and the rep it is credited to.
3. Group the orders by country, by day and by status. Then flag:
   - orders that are cancelled or voided. These may be correctly absent, so list them separately.
   - orders still unpaid or pending
   - orders in the last 48 hours before the cutoff

For `missing_in_fluid`, Fluid has no record to look up. List the back-office ids and days, and say these orders exist only in the back office. Someone should check whether they were placed outside Fluid on purpose.

If there are more than 300 ids, price the first 300 and estimate the rest from their average, saying it is an estimate.

## 5. Find the cause

1. Match the failure groups from step 2 to the missing records by record type, direction and day.
2. Run `run_cli({ command: "fluid", args: ["connect", "unmapped", "<platform>"] })`, never with `--auto-map`. It lists Fluid items with no match in the back office: products and variants, countries, warehouses, member types and similar.
3. For each unmapped item, check whether the missing orders use it. Do this by reading up to 20 of them with `fluid_api("/api/v202506/orders/<id>", "GET")` and comparing SKUs, country and order type. Then name the item, how many missing orders it explains, and what they're worth.
4. If you want to see how similar items are already mapped, run `run_cli({ command: "fluid", args: ["connect", "mappings", "<platform>", "<type>"] })`.
5. Anything left unexplained goes in the report as "cause not found". Give the failure kind and the days it covers.

## 6. Offer fixes (optional, with approval)

Only when an unmapped item explains missing orders and the user wants it fixed now:

1. Propose each mapping on its own: the Fluid item, the back-office item it should match, and the orders it would release. Show them in one `human_in_the_loop` card, and let the user approve or reject each mapping.
2. For each approved mapping, run `fluid connect map` with the exact arguments `fluid connect map --help` shows, passing run_cli's `approval_id`. Then read back `fluid connect mappings <platform> <type>` and confirm the mapping is there.
3. Don't re-send or edit orders. Tell the user the held orders should sync on the next cycle, and offer to re-run this skill in an hour to confirm.

## 7. Write the report

Write `commission-sync/<period end date>-<{{today}}>.md` with `write_file` containing:

- the connection, platform, period and check end (UTC and local)
- one line per day: provider count, matched, and missing on each side, for orders and customers
- per-currency totals on each side, and the difference
- a table of the missing Fluid orders: order number, sale date, country, currency, total, CV, QV, rep, status, and likely cause
- the back-office-only ids
- unmapped items and how many orders each explains, plus any mappings changed in step 6 and who approved them

Read it back with `read_file` and check the row count.

## 8. Report and decide

Lead with the verdict and one sentence:

- **Go:** nothing missing on either side for the period, and totals agree in every currency.
- **Go with known gaps:** missing orders exist, but they are all cancelled, voided or unpaid, or their total is under 0.5% of the period's sales in every currency. List them for adjustment in the next run.
- **Hold the run:** paid orders are missing worth 0.5% or more of sales in any currency, the sync has stopped, or orders from the last 48 hours are missing and their cause isn't fixed yet.

Then:

1. Missing orders by country and currency, with the money and the commission volume.
2. The causes found, biggest first, each with one next step and who should take it: the user, their back-office vendor, or a developer.
3. Back-office-only orders, if any.
4. When to re-run. Usually that is after a fix, or within 2 hours of the cutoff.
5. Where the report file is.

If the period is clean, say so in two lines: the verdict and the counts that prove it.
