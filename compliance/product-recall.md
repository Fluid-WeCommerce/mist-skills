---
name: Product recall
description: Run a product recall or safety hold — list every customer who bought the affected product in the window (narrowed by warehouse, ship dates and country), every autoship, kit and unshipped order that still holds it, stop sales and pause autoships only with approval, send the recall notice the user approves, and re-run to show who has been reached.
icon: siren
---

# Goal

Run a recall or safety hold for one product at {{company.name}} as of {{today}}, so that every customer who has it is told and no more of it ships or renews. Direct-sales and social-selling companies sell mostly supplements, skincare and personal care, and a recall is judged by how many affected buyers were actually reached and acted, not by whether a notice went out. The facts it needs are scattered across orders, autoships, kits and warehouses, and the first hours matter.

At the end the user has:

1. An **affected list**: every customer who bought the product in the window, with what they bought, when, from which warehouse, and how to reach them.
2. A **holds list**: active autoships, enrollment kits and bundles that hold the product, paid orders that haven't shipped, and stock by warehouse.
3. The holds the user approved, applied and read back: the product off sale in the affected markets, affected autoships paused.
4. The recall notice the user approved, sent, and a **reach count** that shows who has been notified and who hasn't.
5. A dated record in the project that the next run picks up.

Run it again on the same recall to refresh the reach count and catch new buyers or renewals. It also works as a **recall drill**: run steps 1 to 3 on any product, time it, and stop.

This skill is not legal or medical advice. Whether to recall, at what depth, and whether to tell a regulator are decisions for the user and their regulatory adviser. In the US, a serious adverse event behind a recall usually has its own 15-business-day reporting deadline for supplements and cosmetics; remind the user of it, and don't decide it.

# Rules

- **Read first, write only with approval.** Steps 1 to 3 change nothing. Each write stage in step 4 and each send in step 5 starts with one `human_in_the_loop` card for that stage, and you END YOUR TURN until the user clicks Approve. At most 3 cards per turn.
- **Never cancel, refund or change a product's text in this skill.** List who needs a refund or replacement for the user's team. Changes to warnings or claims go to the user (and to Moderator, when the company runs one).
- **Health details stay private.** Don't write a customer's symptoms or a reporter's name into the record or the chat; name the product, the reason in a few words, and the date.
- **Talk in plain words.** Name products, warehouses, markets and people. Don't show ids, paths or JSON in the chat.
- If a read is refused, say in plain words which part you couldn't check and carry on. If a write is refused because the user turned on *Ask before making changes*, propose the exact title it returns with `human_in_the_loop`, END YOUR TURN, then retry the same call with `approval_id`. Never retry a refused write another way.

# Steps

## 1. Load the last run and set the scope

1. `list_dir` on `recalls/` in the active project. If a record for this product exists, read the newest with `read_file`, keep its scope, lists, holds and the customers already notified, and skip to step 2 with the same scope unless the user changes it.
2. Ask in one `steps` panel:
   - **Which product?** Find it with `fluid_api("/api/v202604/company/products?filter[status]=active&sort=title", "GET")`, following the pagination (also try `filter[status]=archived` if it isn't there), and read it with `fluid_api("/api/v202604/company/products/<id>", "GET")`. Keep its title, every variant's id, SKU and options, and each variant's per-country entries (`variant_countries`: id, country, `active`).
   - **Which variants?** All, or the ones named (a flavor, a size).
   - **Shipped when?** The first and last date the affected product could have shipped. Default: the last 12 months to {{today}}.
   - **From which warehouses?** All, or the ones tied to the batch. `fluid_api("/api/settings/warehouses", "GET")` lists them and the countries each serves. Fluid doesn't record lot numbers, so warehouse and ship dates are how a batch is narrowed; say the list may be wider than the batch.
   - **Which markets?** All countries the product sells in (from `fluid_api("/api/settings/company_countries", "GET")`), or the ones named.
   - **What kind of action?** A **recall** (customers stop using it and return or discard it) or a **hold** (stop selling and shipping while the company investigates).
3. Note the time you start, for the drill timing.

## 2. Build the affected list

1. `fluid_api("/api/v202506/orders?start_date=<first date>&end_date=<last date>&page[limit]=100", "GET")`, adding `country_isos=<comma-separated ISO codes>` when markets were narrowed, following `meta.pagination.next_cursor` as `page[cursor]` until it is empty. Orders don't filter by product, so read each order's lines with `fluid_api("/api/v202506/orders/<id>", "GET")` when the list doesn't carry `items`.
2. Keep an order when any line's `sku` matches an affected variant's SKU, its `order_status` isn't `draft` or `cancelled`, and (when warehouses were narrowed) its `warehouse_name` is one of them. Keep: order number, date, country, warehouse, the affected line's SKU and quantity, `fulfillment_status`, `financial_status`, and the customer id, name and email.
3. For orders whose `fulfillment_status` is `fulfilled` or `partially_fulfilled`, `fluid_api("/api/tracking_informations?order_id=<id>", "GET")` gives the ship date. Drop orders that shipped outside the window when the user gave one.
4. Group by customer: one row per customer with the units they bought, their latest order and its ship date. For each, `fluid_api("/api/company/v2026-10/customers/<customer_id>/contact-methods", "GET")` tells you whether email or text can reach them. Count customers with no way to reach them.
5. When there are more than 5,000 orders in the window, tell the user how long it will take and offer to narrow it first. Never sample a recall list.

## 3. Build the holds list

1. **Unshipped orders.** From step 2, orders that are paid (`financial_status` `paid`) and whose `fulfillment_status` isn't `fulfilled`. List them by warehouse; these must not ship.
2. **Autoships.** `fluid_api("/api/subscriptions?status=active&search=<product title>&per_page=100&page=1", "GET")`, then the next `page` until `meta` shows no next page. The search also matches customer and plan names, so keep only subscriptions whose `variant` is an affected variant (confirm with `fluid_api("/api/subscriptions/<token>", "GET")`). Keep subscription number, token, customer, country and `next_bill_date`. Flag every one that renews within 7 days.
3. **Enrollment kits.** `fluid_api("/api/v202604/company/enrollment-packs", "GET")`, then `/<id>` for each; a kit holds the product when a row in `member_enrollable_products` or `subscription_enrollable_products` has an affected variant or the product.
4. **Bundles.** `fluid_api("/api/v202604/company/products?filter[bundle]=true&filter[status]=active", "GET")`, then read each bundle and look for the product in its `bundle_groups`.
5. **Stock.** `fluid_api("/api/inventory_levels?variant_ids=<comma-separated affected variant ids>", "GET")` for units per warehouse.

Show a short summary first, then the tables:

> "312 customers bought the vanilla protein from the Utah warehouse between March 1 and November 30. 287 can be reached by email. 41 autoships still hold it, 9 of them renew this week. 6 paid orders haven't shipped, and Utah has 1,140 units on hand. Two enrollment kits include it."

| List | Count | Most urgent |
|---|---|---|

with rows for customers, autoships, unshipped orders, kits, bundles and stock. Write the time taken.

## 4. Apply holds, stage by stage

Ask which holds the user wants. For each one they choose, propose a `human_in_the_loop` card (source `"agent"`, a title such as `Take Vanilla Protein off sale in US and CA`, suggestion_id `product-recall:<product id>:<stage>`, the list in plain words as `description`), END YOUR TURN, and after Approve run it and read it back:

1. **Stop selling in the affected markets.** For each affected variant and country: `fluid_api("/api/v202604/company/products/<id>", "PATCH", { "product": { "variants_attributes": [ { "id": <variant id>, "variant_countries_attributes": [ { "id": <variant country id>, "active": false } ] } ] } })`. Read the product back and confirm each entry shows `active: false`. Archiving is the user's call after the recall, through the `sales/retire-a-product` skill.
2. **Pause affected autoships.** For each: `fluid_api("/api/subscriptions/<token>/pause", "POST")`, soonest renewal first. Read each back and confirm its status is paused. A refusal returns its reason; list that subscription for the user's team.
3. **Unshipped orders, kits and bundles.** This skill doesn't hold orders or edit kits. Hand the user the unshipped orders by warehouse to stop with their warehouse team, and the kits and bundles to change (or run `sales/retire-a-product` for the kits).

## 5. Send the notice

1. Draft the customer notice with the user: what the product is (name, size or flavor, and how to tell it apart), the shipping window, the reason in plain words, what to do now (stop using it, and return or discard it), how the company will make it right (refund or replacement), and who to contact. Add the company's reporting line for anyone who had a reaction, and a line telling anyone with a serious reaction to get medical help. No promotion, no claims. Show it, and the reps' version if the user wants one to forward to their teams.
2. **Check what was already sent.** For each customer, `fluid_api("/api/company/v2026-10/messages?customer_id=<customer id>&query=<product title>&created_after=<recall start date>", "GET")`. Skip anyone already sent this notice.
3. Card title `Send the <product> recall notice to <n> customers`, with the full text and the count. After Approve, for each customer: `fluid_api("/api/company/v2026-10/messages/email", "POST", { "customer_id": <customer id>, "subject": "<subject>", "text": "<notice>", "message_type": "transactional", "reply_to": "<reply address>", "idempotency_key": "recall-<product id>-<recall start date>-<customer id>" })`. For customers reachable only by text, the same through `/api/company/v2026-10/messages/sms` with `customer_id`, `text` and `message_type: "transactional"`, as its own approved card.
4. Report how many were accepted, and any Fluid refused with its reason in plain words.

## 6. Reach count and record

1. **Reach count.** For every customer on the affected list, `fluid_api("/api/company/v2026-10/messages?customer_id=<customer id>&query=<product title>&created_after=<recall start date>", "GET")` and keep each message's `status`. Count **delivered**, **sent but not delivered** (bounced or failed), **not sent** and **no way to reach**. Add replies or returns the user tells you about. Re-run step 2 for orders placed since the last run, and step 3.2 for autoships that renewed anyway.
2. Write `recalls/<product slug>-<recall start date>.md` with `write_file`:
   - Date, company, who ran it ({{user.name}}), the scope (product, variants, window, warehouses, markets, recall or hold) and the time the lists took.
   - Counts: customers, reachable, autoships, unshipped orders, kits, bundles, stock by warehouse.
   - Holds applied, with times, and holds left to the team.
   - The notice text, when it was sent, and the reach count.
   - Customers not yet reached, by first name, order number and reason (no contact method, bounced), for the team to call.
   - Open items and the date of the next check (in 3 days while customers remain unreached).
3. End with the path to the record, the reach percentage in one line, and a reminder that the decision to report to a regulator, and its deadline, belongs to the user and their adviser.
