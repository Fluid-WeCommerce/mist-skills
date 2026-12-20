---
name: Tax calculation check
description: Find the orders whose sales tax came from a backup rate, a failed or timed-out calculation, or a product with no tax category, trace each to its cause, and get a fix list ranked by the tax you may owe but didn't collect.
icon: calculator
---

# Goal

Check that {{company.name}} charged the right sales tax, VAT or GST at checkout over the last 30 days ({{thirty_days_ago}} to {{today}}), unless the user names another window (at most 90 days). Your tax provider (Avalara, a tax app, or Fluid's own tables) calculates tax for each cart. When that calculation fails, times out or falls back to a backup rate, or a product has no tax category, the order still goes through, but its tax may be too low. If too little was collected, the company owes the difference itself. This check finds those orders, shows why they happened, and gives the team a fix list.

This is the checkout side. To check that tax already collected reached the provider before a return is filed, run `finance/sales-tax-filing-check`.

# Rules

- **Read only.** This skill changes nothing. Product tax categories, provider settings and addresses are fixed by the company's team after they read the report.
- **Talk in plain words.** Refer to orders by order number, products by name and countries and states by name. No ids, paths, JSON, error codes or provider names for internal statuses in the chat. Put a provider's message into plain words.
- **Don't give tax advice.** Say what was calculated and what wasn't. Whether a product is taxable somewhere, and whether to pay tax that wasn't collected, is for the company's tax adviser.
- Money amounts are decimal strings. Total them only within one currency.
- Never show a customer's address. A state or country name is enough.

# Steps

## 1. Who calculates tax, where

`fluid_api("/api/v202604/company/tax_settings", "GET")`.

- If it answers **404**, tax settings aren't turned on for this company. Say so in one line and continue from step 4 (product tax categories still matter).
- For each entry in `data.tax_settings.countries`, note the country (`iso`), `served_by`, `effective_tax_class`, `avalara.effective_send_product_tax_code` and `setup_risks`.
- Flag straight away, before anything else:
  - a country whose `served_by` is `no_tax` or whose `effective_tax_class` is `tax_free`: orders there carry no tax at all (sometimes intended; ask);
  - a country whose `served_by` is `sandbox_avalara`: its tax comes from a test account, not real rates;
  - a country whose `served_by` is `sovos_unavailable`: the chosen provider can't serve it;
  - any `setup_risks`, in plain words.
- Keep `data.tax_settings.avalara.settings.excluded_product_ids` (products deliberately sent without tax) and `shipping_tax_code`.

## 2. Every calculation that wasn't a live answer

1. `fluid_api("/api/v202604/company/tax_quote_events/capability", "GET")`. If `data.tax_quote_activity.enabled` is false, the calculation history isn't turned on: say so in one line, suggest asking Fluid support to turn on tax quote activity, skip to step 4, and use the order check in step 3.4 instead.
2. Split the window into chunks of at most 7 days. For each chunk and each status `fallback`, `error` and `timeout`:
   `fluid_api("/api/v202604/company/tax_quote_events?filter[status]=<status>&filter[from]=<chunk start>&filter[to]=<chunk end>&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]` with the same filters until it is null. If a call answers 503, retry once with a 1-day chunk.
3. Keep `occurred_at`, `order_id`, `cart_id`, `country_code`, `provider`, `status`, `fallback_reason`, `error_class`, `error_message`, `tax_total`, `currency`, `environment`, `mocked` and `droplet_label`.
4. Also pull `filter[status]=zero` for the same window, for countries where step 1 says a provider calculates tax. A zero-tax answer is often correct (an exempt product or buyer, a state with no sales tax), so these are a list to glance over, not a finding.
5. Separate **carts that never became orders** (`order_id` null) from **orders**. Only orders matter for tax owed; carts are counted to show how often checkout hit the problem.

If `GET /api/v202604/company/avalara_records_access` answers `data` true, also read `fluid_api("/api/v202604/company/tax_quote_logs?filter[status]=<status>&filter[from]=…&filter[to]=…&page[limit]=100", "GET")` for `error`, `timeout` and `fallback`, paged the same way, and add any order the first list missed.

## 3. Look at each affected order

1. Group the order rows from step 2 by order. An order can have several attempts; it counts as affected when **none** of its attempts in the window has status `success`, `exempt` or `zero`. Check by reading `fluid_api("/api/v202604/company/tax_quote_events?filter[order_id]=<order id>", "GET")` for the 25 largest orders, and assume the rest follow their first row.
2. For each affected order (all of them up to 200, then the 200 largest by order total), `fluid_api("/api/v202506/orders/<id>", "GET")`. Keep the order number, date, country, state, `order_status`, subtotal, shipping, the tax charged and each line's product, SKU, quantity and price.
3. Skip orders that are `cancelled` or fully refunded: no tax is owed on them. Count them.
4. If step 2 couldn't run (no quote history), sample instead: `fluid_api("/api/v202506/orders?start_date={{thirty_days_ago}}&end_date={{today}}&page[limit]=100", "GET")`, paged by `meta.pagination.next_cursor`, and keep orders shipped to a country from step 1 that has a provider but whose tax charged is zero. Treat those as **possibly untaxed**, not confirmed.

## 4. Products with no tax category

1. `fluid_api("/api/company/v1/products?status[]=active&per_page=100&page=<n>", "GET")`, page by page until `meta.pagination.total_pages`.
2. For each active product, `fluid_api("/api/company/v1/products/<id>", "GET")` and read `tax_category_id` and `tax_category` (its code and title), `international_tax_type`, `bundle` and the title. With more than 300 active products, check the products that appear on orders in the window first, then the rest by sales.
3. List as **no tax category** every active product with `tax_category_id` null, unless it's in the excluded list from step 1. Where step 1 says a country sends product tax codes to the provider, these products are taxed as general goods there.
4. List as **worth a second look** products whose category title clearly doesn't match the product title (for example a supplement filed as general goods or as food, a digital product filed as a physical good, or a kit or bundle containing items of different kinds). Say why in one line, and leave the decision to the team. To see the category's place in the list, `fluid_api("/api/tax_categories/<id>", "GET")` or `fluid_api("/api/tax_categories?search=<word>", "GET")`.
5. Count how many orders in the window included each product with no category, from step 3's lines and from the orders sample.

## 5. Find the cause

Put every affected order into one of these groups, in plain words:

- **Provider account problem:** `error_message` or `fallback_reason` says the account, credentials, licence or company code was refused, or rows show `environment` `sandbox` or `mocked` true. Often a whole country, all at once.
- **Provider slow or down:** `timeout`, or errors that cluster in a few hours across many countries.
- **Address couldn't be placed:** the message says the address, postal code or region is missing or unknown.
- **Product tax code:** the message names an unknown or invalid tax code, or the order contains a product from step 4 with no category.
- **Tax app didn't answer:** `provider` is `droplet`; name the app from `droplet_label`.
- **Other:** anything else, with the message in plain words.

For a group that came from one country or one day, say so: a provider outage on 14 November looks very different from one product with no tax category on every order for a month.

## 6. Tax that may be missing

For each affected order still counted after step 3.3, estimate what wasn't collected, and label it an **estimate**:

- If the company calculates with Avalara in that country, ask the provider what the tax should have been: `fluid_api("/api/v202604/company/tax-quotes", "POST", { "reference": "<order number>", "currency_code": "<currency>", "ship_to": { "country_code": "<ISO>", "state": "<state code>", "postal_code": "<postal code from the order>" }, "items": [ { "id": "<SKU>", "price": <unit price>, "quantity": <qty>, "tax_code": "<the product's tax category code, if any>" } ] })`, adding a line for shipping with the shipping amount and the shipping tax code from step 1 for up to 25 orders, largest first. This quote is never committed, but each new one counts as a call on the company's Avalara account, so stay within 25. Look the request shape up with `fluid_api_docs` before the first call. Read `data.tax_quote.tax_total`. If it answers 422 (not an Avalara country, no active Avalara account, or too little address), skip that order.
- Otherwise, use the tax charged on that country's or state's normal orders in the window (tax charged divided by subtotal on orders with a live answer) as the rate.
- Missing tax is the estimate minus the tax charged, never below zero.

Total by currency, and by state or country, so the team can see where the exposure is.

# Report

Lead with the verdict in one line: **Tax was calculated live on every order** or **Fix these**, with the count of affected orders and the estimated missing tax per currency.

Then, only the sections that have something in them:

1. **Whole countries at risk** (Critical): countries with no tax, a test account, an unavailable provider, or setup warnings from step 1, with orders in the window and their sales.
2. **Orders taxed without a live answer:** one table per cause group (order number, date, country and state, order total, tax charged, estimated tax, what happened in plain words), largest gap first, then the fix and who does it: the company's team for products and addresses, the provider or the app's owner for account and outage problems.
3. **Products with no tax category:** product, how many orders it was on, and the category the team should consider, with **worth a second look** products below.
4. **Missing tax by state and country:** estimate per currency, with the orders behind it.
5. **Checkout attempts that hit the problem but didn't become orders:** count by cause, collapsed.
6. **Zero-tax answers** from step 2.4, collapsed at the end, as a list to glance over.

Close with the next step: fix the causes in step 5, set a tax category on every product listed (start with the ones on the most orders), take the missing-tax totals to the tax adviser to decide whether to pay or correct them, and run this check again next month, or the week after a provider problem.
