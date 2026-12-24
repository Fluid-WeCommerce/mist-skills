---
name: Cross-border customs check
description: Find every market you ship to from a warehouse in another country, check who pays the import duties on each, list the products crossing those borders without a customs code, origin or weight, count the orders refunded over fees charged at the door, and fill the details you confirm.
icon: globe-lock
---

# Goal

Give {{company.name}}, as of {{today}}, a clear picture of every **cross-border route**: a country it sells in that ships from a warehouse in another country (Canada from Utah, the US from Ontario, the EU from the UK). Then hand over a fix list, and fill the customs details the user confirms.

Every parcel on those routes crosses a border, and the rules there have changed fast. The US stopped letting small parcels in duty-free from any country on 29 August 2025. The EU started charging a flat €3 duty per item type on parcels under €150 on 1 July 2026. Customs needs each item's customs code (Harmonized System or HS code), country of origin and weight. A product missing one gets held or delayed. When the customer pays the duties at the door, many refuse the parcel, and the company pays freight both ways and loses the order. Social-selling companies feel this twice, because the rep who made the sale loses the customer's trust too.

At the end the user has:

1. A route table: from which warehouse, to which country, who pays the duties, orders, revenue and average order value over the window.
2. A product list: every variant shipping across borders that is missing a customs code, origin or weight, or carries a code that looks wrong, ranked by units shipped.
3. A door-fee count: orders refunded on each route over customs fees, refused or returned parcels, and what they cost.
4. A rule sheet: each destination's current low-value import rule, with its source and the date it was read, against the route's average order.
5. A dated record in the project, and any customs details the user confirmed, filled in Fluid.

# Rules

- **Read first, write only with approval.** The only writes are a variant's customs code, origin and weight, and a route's duty terms, and each goes through `human_in_the_loop` first. Never move a country to a different warehouse.
- **Codes are confirmed by a person.** Suggest a customs code with your reasoning. Write it only after the user (or their customs broker) confirms it. Never present a code, a duty rate or a restriction as final.
- **Only rules you can source.** Every import rule comes from the customs authority's own page, fetched this run, or from the user. Record the page and the date. If a page can't be read, ask the user, or mark the rule "not checked".
- **Estimates are labeled.** Fluid holds no duty amounts. Any duty cost is an estimate from order values and a rate the user gives you; say so.
- **Talk in plain words.** Name countries, warehouses and products. Don't show ids, paths or JSON in the chat.
- If a read is refused or a feature is off, say in plain words which part you couldn't check and carry on with the rest.

# Steps

## 1. Load the last run and ask what's needed

1. Look for `customs-check/` in the active project with `list_dir`. If there is an earlier run, read the newest with `read_file` and keep its confirmed codes, the rules it read and the user's answers.
2. Ask the user in a `steps` panel, prefilled from the last run:
   - **Window:** default the last 90 days.
   - **Customs broker:** whether they use one, and who confirms codes (themselves, the broker, or a named person).
   - **Fill details:** whether to fill confirmed customs details in Fluid this run (default: list only).
   - **Words that mean a door-fee problem:** default "customs", "duty", "duties", "import", "fee", "refused", "return to sender", "RTS", "not collected".

## 2. Map the routes

1. `fluid_api("/api/settings/company_countries", "GET")` for every country the company sells in, with its `warehouse` and its `customs` terms (`DDP`: the company pays duties and import taxes before delivery; `DAP`: the customer pays at the door).
2. `fluid_api("/api/settings/warehouses", "GET")` for each warehouse's name, `country` and whether it is active.
3. A **route** is a selling country whose warehouse is in a different country. Countries served from the same country are domestic; leave them out.
4. `fluid_api("/api/company/v2026-10/warehouses/routing-summary", "GET")` to confirm each country's warehouse. If it answers 404, the company doesn't use this feature; rely on step 1.
5. Flag every route whose `customs` is empty: no one has decided who pays.

## 3. Orders on each route

1. Work out `<start>` from the window. For each route's country, call `fluid_api("/api/v202506/orders?country_isos=<ISO>&start_date=<start>&end_date={{today}}&page[limit]=100", "GET")` and follow `meta.pagination.next_cursor` as `page[cursor]` until it is empty.
2. Keep paid orders whose `warehouse_id` is the route's warehouse. Count them, sum their totals, and work out the average order value in the route's currency.
3. For up to the 300 most recent kept orders per route, `fluid_api("/api/v202506/orders/<id>", "GET")` for the items (`variant_id`, `quantity`) and `refunds`. Add up units per variant per route. With more than 300 orders, say the units are a sample and scale them by the order count.
4. `fluid_api("/api/subscriptions?status=active&per_page=100", "GET")`, paged with `page`, and count active autoships whose customer's `default_address.country_code` is a route's country. Those customers meet the rule every month.

## 4. Customs details on the variants that cross

1. For each variant from step 3, `fluid_api("/api/company/v1/variants/<variant_id>", "GET")` and read `hs_code`, `country_of_origin`, `weight`, `unit_of_weight`, `physical` and `lock_version`. Skip variants with `physical: false`.
2. Flag a variant when:
   - it has no customs code, no country of origin, or no weight
   - its customs code has fewer than 6 digits once dots and spaces are removed
   - other variants of the same product carry a different code (unless they really are different goods, such as a different size of a different material)
3. Enrollment kits and bundles cross as the items inside them. `fluid_api("/api/v202604/company/enrollment-packs", "GET")` and `/<id>` for each kit's products, and check those variants too.
4. Rank the flagged variants by units shipped across borders, top first.
5. For each missing code, suggest one from the product's title, description and ingredients (read with `fluid_api("/api/v202604/company/products/<product_id>", "GET")`), with one line of reasoning and the chapter it belongs to. Mark every suggestion **unconfirmed**.

## 5. Door-fee refunds

1. From the step 3 orders, keep those with `refund_total` above zero. For each refund, `fluid_api("/api/company/refunds/<id>", "GET")` and read its `reason`.
2. Also read team notes on those orders with `fluid_api("/api/customer_notes?resource_type=Order&resource_id=<id>", "GET")`.
3. Count a refund as a door-fee problem when its reason or a note matches the words from step 1. Per route, report the count, the refunded value, and the share of the route's orders.
4. Quote one or two reasons in the customer's words, without names.

## 6. The rules on each destination

1. For each destination country on a route, `web_fetch` the customs authority's own page on low-value imports (for example CBP for the US, the European Commission's taxation and customs pages for the EU, the CBSA for Canada, HMRC for the UK) and read: any duty-free or flat-rate limit, how it is charged (per parcel or per item type), and any special tariff on goods from the route's origin country. Record the page and the date read.
2. If the user's last run has a rule read in the last 30 days, reuse it and say so. If a page can't be read, list every missing rule in one `steps` panel for the user to fill or mark "not checked".
3. For each route, compare its average order value with the destination's limit, and say what share of its orders sit above it.
4. Optional: `fluid_api("/api/v202604/country/atlas/<iso>", "GET")` for Fluid's Country Atlas notes on the destination. Quote it as a guide, not as legal advice.

## 7. Who should pay, per route

1. For each route where the customer pays at the door (or nobody has decided), ask the user in one `steps` panel for a rough duty rate for the route's main product type, from their broker if they have one. Offer "skip" for routes they don't know.
2. Show, per route: estimated duties the company would pay a month (orders × average value × rate, labeled an estimate) against door-fee refunds a month and the orders and repeat orders they cost.
3. Recommend one option per route in one line, and say what would change your mind.

## 8. Fix, with approval

Only if the user said yes to filling details in step 1:

1. Show the confirmed details in a `steps` panel, one row per variant: product, customs code, origin, weight. Let the user edit or untick rows. Codes they didn't confirm stay out.
2. `human_in_the_loop` with the list. On approval, for each row: read the variant again for a fresh `lock_version`, look up the origin country's id with `fluid_api("/api/countries", "GET")`, then `fluid_api("/api/company/v1/variants/<variant_id>", "PATCH", { "variant": { "lock_version": <n>, "hs_code": "<code>", "country_of_origin_id": <id>, "weight": "<weight>", "unit_of_weight": "<unit>" } })`. Leave out a field you aren't changing. On a conflict, read it again and retry once. Read each one back and confirm it.
3. For a route with no duty terms where the user picks who pays: `human_in_the_loop`, then `fluid_api("/api/settings/warehouses/<warehouse_id>/assign_to_country", "PATCH", { "country_code": "<ISO>", "customs": "DDP" | "DAP" })` with the route's **current** warehouse, so nothing moves. Read `/api/settings/company_countries` back to confirm.
4. If a route's change of who pays affects what customers see at checkout or on the shipping policy page, say so, and suggest the user updates the policy text. Don't edit it.

## 9. Save the record

Write `customs-check/{{today}}.md` with `write_file`:

- Date, company, who ran it ({{user.name}}, {{user.email}}), and the window.
- The route table, including routes with no duty terms.
- The flagged variants by route, with the suggested codes marked confirmed or unconfirmed, and who confirmed them.
- Door-fee refunds per route, with the words matched.
- The rule sheet, with each source page and the date read.
- The per-route recommendation on who pays, and its estimate.
- What was changed in Fluid this run, and what is still open.
- A re-check date: 90 days from today, or sooner if a rule on a route changes date in that time.

End with the path to the record, the single route that needs a decision first, and the number of variants still missing customs details.
