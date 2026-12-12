---
name: Revenue outlook
description: Forecast the next three months of revenue with likely, low and high cases, built from autoship renewals already scheduled, how much of them usually settles, and the company's own seasonal pattern of one-time sales, then score the last outlook against what actually happened.
icon: trending-up
---

# Goal

Tell {{user.name}} what {{company.name}} will most likely sell in the current month and the next two, with a low and high case, so they can plan inventory buys, commission cash, hiring and promotions on a number instead of a hunch. Direct-sales and social-selling revenue has two parts that behave very differently. **Autoship renewals** are mostly known in advance: they are already scheduled, and the only question is how many settle. **Everything else** (one-time customer orders, rep orders, enrollment kits) follows the season and the field's activity. This skill forecasts each part on its own evidence, adds them, and says which assumptions matter most.

# Rules

- **Read only.** This skill changes nothing in Fluid. Its only write is the outlook file in step 7, in the active project.
- **A forecast is a range.** Always give likely, low and high, and the two or three assumptions that separate them. Never present the likely case as a promise.
- **One currency.** `orders/stats` reports money in the company's base currency. If the subscription calendar's `currency` differs from it, repeat its calls per country with `country=<ISO>` and convert each total with `fluid_api("/api/currencies/convert?amount=<n>&from=<cur>&to=<base>", "GET")`, naming the rate and its date.
- **Label every number.** Say which figures were read from Fluid, which you computed, and which are forecast. Name the window behind every rate.
- **Talk in plain words.** Months, markets and money. No paths, field names, ids or JSON in the chat.

# Steps

## 1. Monthly sales history

For each of the last 24 full calendar months (fewer if the company is younger), plus the current month to date, call:

`fluid_api("/api/v202506/orders/stats?start_date=<first>&end_date=<last>&status=completed", "GET")`

Add `refresh=true` for the current month. Keep `stats.total_amount_base`, `stats.total_count` and `stats.average_amount_base`. Mark any month with a known one-off (a launch, a big promotion, a price change, an outage) if the user mentions one or the month is more than 40% above or below its neighbours: ask the user in one line whether to keep it in the baseline.

## 2. Autoship actually settled

For each of the last 12 full months and the current month, call:

`fluid_api("/api/v202604/analytics/subscription_billing/calendar?month=<YYYY-MM>&tz=<company time zone>", "GET")`

From `totals`, keep `all_renewal_amount` (everything that fell due that month), `succeeded_amount` (what actually settled) and `failed_amount`. For each full month compute the **settle rate** = `succeeded_amount` ÷ `all_renewal_amount`. Use the median of the last six full months as the likely rate, and the lowest and highest of those six as the low and high rates.

**One-time and other sales** for each month = the month's `total_amount_base` from step 1 minus that month's `succeeded_amount`. If a month's result is negative or the currencies don't match, stop and convert per country as the Rules say before going on.

## 3. Autoship ahead

- **The current and next month:** call the calendar for each with `month=<YYYY-MM>`. Read per day `scheduled_amount` (still to bill), `at_risk_amount` (renewals with dunning trouble), `overdue_amount` (past the retry window, which automatic billing won't collect) and, for days already run, `succeeded_amount`.
  - Current month autoship = already `succeeded_amount` + (`scheduled_amount` − `at_risk_amount`) × likely settle rate + `at_risk_amount` × half the likely settle rate. Leave `overdue_amount` out.
  - Next month autoship: same formula on its scheduled days.
- **The month after:** the calendar only knows each subscription's **next** bill date, so a monthly autoship that bills next month doesn't appear again in the month after. Don't read that month's calendar as the forecast. Instead, take next month's autoship forecast and scale it by the monthly subscriber change from `fluid_api("/api/v202604/analytics/dashboard/subscription_engine", "GET")`: `subscribers.net_new_this_month` ÷ `subscribers.active`. Show `cancels.this_month` against `cancels.typical`. If cancellations are running above typical, use the higher churn in the low case.
- `subscription_engine` sums bare price and reads low for renewals with quantity above one. Use it only for the subscriber change, never for amounts.

## 4. One-time and other sales ahead

For each forecast month M:

1. **Seasonal shape:** M's one-time sales last year ÷ the average one-time month in the 12 months before it. With less than 13 months of history, use 1.0 and say there is no seasonal read yet.
2. **Current level:** the average one-time sales of the last three full months, divided by the average of their own seasonal factors, so a strong December doesn't inflate February.
3. **Likely** = current level × M's seasonal factor. For the current month, check the month to date against the same days last month and last year (`fluid_api("/api/v202604/analytics/dashboard/trend", "GET")` gives this month's daily line against last month and last year and an expected range). If the month is already tracking clearly above or below, move the likely case halfway toward the pace.
4. **Low and high:** take how far each of the last 12 months' one-time sales landed from what this same method would have predicted for it. Use the second-worst miss below and the second-best above as the low and high cases. With fewer than 12 months, use ±15% and say so.

Optionally read `fluid_api("/api/v202604/analytics/dashboard/field_momentum", "GET")` for reps active month to date against the same point last month. A drop of more than 10% in active reps is a reason to lean toward the low case, so say it.

## 5. Score the last outlook

Look for earlier outlooks with `list_dir("outlooks")`. If one covers a month that has now closed, read it with `read_file`. Compare its likely case with the month's actual `total_amount_base`, split into autoship and one-time. Report the miss in money and percent, and which part caused most of it. If misses keep running the same way (say, autoship always over), say how you adjusted this outlook for it.

## 6. Report

Lead with one line: the likely total for the three months and the range, for example *"About $2.41 million over December to February, likely between $2.22 and $2.55 million."* Then:

1. **A table by month:** autoship (likely), one-time and other (likely), total likely, low, high, and the same month last year.
2. **What's already locked in:** autoship already scheduled for the current and next month, the share usually collected, and how much is at risk from payment trouble.
3. **The assumptions that matter most:** two or three, in plain words, each with what it's worth in money. For example: "every point of autoship settle rate is about $9,000 a month"; "February has been 12% below January for two years".
4. **How the last outlook did,** from step 5, in one line, or "first outlook, nothing to score yet".
5. **One thing to act on now:** the step that protects or moves the most money in the window, such as working the at-risk renewals, a promotion timed for a weak month, or stock for a strong one. If it belongs to another skill (`sales/stalled-order-recovery`, `operations/autoship-stock-runway`, `sales/sales-change-breakdown`), name it and offer to run it with `run_skill`.

## 7. Save the outlook

Write the table, the settle rates and seasonal factors used, the windows behind them and today's date to `outlooks/revenue-outlook-{{today}}.md` with `write_file`, so the next run can score it. Tell the user where it is in one line.
