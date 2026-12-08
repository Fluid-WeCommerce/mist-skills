---
name: Agent shipping promise check
description: Check, country by country, whether a shopper's AI agent could quote this store's shipping price, free-shipping threshold and delivery time before checkout, from the store's shipping methods and rate tables, and list the gaps to fix first.
icon: truck
---

# Goal

Shopping agents compare stores on what shipping costs and when the parcel arrives before they ever reach checkout. Shopify's Catalog API began returning a shipping price and delivery dates for each variant on 2026-12-04, so an agent comparing {{company.name}} with a Shopify store now sees theirs. An agent can only quote what the store has set up: an active shipping method for the country, a rate that covers the cart, a free-shipping threshold if one exists, and a delivery-time estimate in words.

This skill reads {{company.name}}'s shipping methods and rate tables and reports, per country, what an agent could quote and what is missing. It is read-only: it changes no shipping method, rate or product. Report only what the API returns. Do not guess carrier prices or delivery dates. Today is {{today}}.

# Steps

1. **List the countries the store sells in.** `fluid_api("/api/settings/company_countries", "GET")`. Keep each country's code and name. If the user names countries, check only those.
2. **List the shipping methods.** `fluid_api("/api/v2025-06/shipping_methods?status=active&per_page=250", "GET")`, then page through with `page` until `meta.pagination.total_pages` is reached. For each method keep `id`, `name`, `delivery_time_estimate`, `rate_type`, `rate_type_unit`, `currency_code`, `all_countries`, `priority` and `warehouse_id`. Also read `status=draft` methods once, only to name them in the report as "not live".
3. **Read each method's rate table.** For each active method, `fluid_api("/api/v2025-06/shipping_methods/<id>/shipping_method_rates", "GET")`. Each rate has `country`, `region`, `rate_type_min`, `rate_type_max` and `price`. A rate with `price` 0 and a `rate_type_min` above 0 is a free-shipping threshold (for example, free from 50.0 in a price-based table).
4. **Work out, for each country from step 1, what an agent could quote.** A method serves a country if `all_countries` is true or the country has at least one rate in its table.
   - **No shipping method:** no active method serves the country. An agent cannot quote shipping, and checkout cannot offer a method there either.
   - **No delivery estimate:** a serving method has an empty `delivery_time_estimate`. The agent has a price but no date.
   - **Estimate is not a date range:** the text has no number or unit an agent can read (for example "fast" or "ships soon"). Say which text.
   - **Gap in the rate table:** the table for the country does not start at 0 or leaves a hole between one row's `rate_type_max` and the next row's `rate_type_min`. A cart value in the hole has no rate.
   - **Only one speed:** one method serves the country. Agents that compare "cheapest" and "fastest" then show one option. Note it; do not call it an error.
   - **Free-shipping threshold:** the lowest `rate_type_min` with a price of 0, if any, in the method's currency. Say if there is none.
   - **Currency mismatch:** a method's `currency_code` differs from the currency the country sells in. Report both and say who should confirm.
5. **Sample the cheapest and the fastest.** For each country, name the cheapest active method (lowest price on the first rate row) and the fastest one (the lowest number in its `delivery_time_estimate`). If two estimates cannot be compared, say so and do not rank them.
6. **Output** these headings, in this order:
   - **Verdict** - one sentence: of N countries checked, how many have a price, a date range and no rate gaps an agent could quote.
   - **By country** - a table: country, active methods, cheapest (name, price), fastest (name, estimate), free-shipping threshold, problems. Use "none" where nothing exists.
   - **Fix first** - at most 8 rows, in this order: countries with no method, then missing delivery estimates, then rate-table gaps, then everything else. Each row says the shipping method, what to change and where (Shipping methods in the admin). Do not rewrite a rate; the merchant picks the numbers.
   - **Draft estimate wording** - for each method with a missing or unreadable estimate, offer one line in the form "3-5 business days" for the user to edit. Mark clearly that these are suggestions with no real carrier data behind them, and that the merchant should confirm them against their warehouse and carrier.
   - **Not checked** - what this cannot see: carrier-quoted rates that are calculated at checkout, delivery customizations that hide a method at checkout, taxes and duties, and whether a particular agent platform reads the numbers. End by asking whether the user wants the findings saved as a note.
7. **Save only if the user asks.** Write `shipping-promise/{{today}}.md` with `write_file` containing the table, the fix list and the date it was read. Write nothing to Fluid.

# What this skill does not do

It does not edit shipping methods or rates, add countries, create a delivery estimate on its own, or tell the merchant what an AI agent will show for a given variant. For the cart path an agent follows after it quotes shipping, run **Agent Checkout Dry Run**. For the files an agent reads first, run **Agent Door Check**.
