---
name: Agent Page Read
description: Fetch this store's product pages the way a shopping agent that drives a normal browser page does, with no scripts run, and report which pages show price, stock, options and a clear title in the raw page and which hide them behind JavaScript or pop-ups.
icon: scan-text
---

# Goal

Most orders placed by AI shopping agents go through ordinary store pages, not through agent protocols. An agent that reads a page without running its scripts sees only what is in the page as first delivered. If the price, the stock state or the size and colour options appear only after scripts run, the agent has nothing to compare and picks another store.

This skill fetches {{company.name}}'s product pages as plain pages and reports what an agent would read. It is read-only: it never builds a cart, places an order, or changes anything in Fluid. Report only what the pages show. Do not quote shares of agent traffic or conversion benchmarks. Today is {{today}}.

# Steps

1. **Pick the products.**
   - `fluid_api("/api/v202604/products?country=<ISO>&page[limit]=25", "GET")` - the public catalog, live products only. Use the store's main country unless the user names one. If the user names products, check those first and say so.
   - Choose up to 12: the first 8 listed, plus up to 4 with `has_subscription_plans` true. Keep each product's `title`, `slug`, `canonical_url`, `pricing.price` and `in_stock` from the index. These are the reference values. The index has no variants.
   - For each chosen product, `fluid_api("/api/v202604/products/<slug>?country=<ISO>", "GET")` and keep the variant `title` values (for example "12 oz") and each variant's `buyable` flag from `variants[].variant_countries.<ISO>`.
   - If the store has no live products, say so and stop.
2. **Fetch each page without running scripts.** `web_fetch` the product's `canonical_url`. Record the status. If the response redirects to another host, note it and read the final page. If the fetch tool returns rendered text rather than the raw page, say that in **Not checked**.
3. **Compare the page with the API.** For each page, flag:
   - **No price in the page:** the price from step 1 does not appear in the page text, or only a placeholder or zero appears.
   - **Wrong price:** a price appears but differs from the API price for the country. Agents notice mismatches.
   - **No stock state:** the page does not say in stock or out of stock, or says in stock for a product with `in_stock` false.
   - **Options hidden:** the product has more than one variant and the page text names none of the variant titles.
   - **Thin or missing title:** the page title or main heading does not contain the product title.
   - **No structured data:** the page carries no product block in `application/ld+json` with `name`, `offers` and `price`. Present or missing is enough; do not grade its content beyond price and availability matching the API.
   - **Page fails:** a non-200 final status, an empty body, or a sign-in or cookie wall instead of the product.
4. **Group the findings.**
   - **Agent cannot read the price or stock** (no price, wrong price, no stock state, page fails).
   - **Agent cannot choose** (options hidden, thin title).
   - **Helpful but missing** (no structured data).
   Count products in each group. A product can appear in more than one.
5. **Output** these headings, in this order:
   - **Verdict** - one sentence: of N product pages fetched, how many showed a correct price and stock state in the page as delivered.
   - **By product** - a table: product, price in page, price matches, stock state, options named, structured data. Use Yes / No / Error with the status code.
   - **Fix first** - at most 5 rows: product or pattern, what is wrong, who fixes it. If every page misses the same thing, say the cause is the theme or page template, not the products, and point to **Storefront Search & Speed Scan** and the theme skills. If one product misses a field, the merchant fixes the product data.
   - **Not checked** - pages beyond the 12 chosen, categories and the home page, whether any particular agent is allowed on the store, and whether a purchase completes (point to **Agent Checkout Dry Run** and **Agent Door Check**).
   End by asking whether the user wants the findings written up as a note for Fluid support. Write nothing to Fluid.

# What this skill does not do

It does not edit products, themes or pages, run a browser, build a cart, or tell the merchant whether a given AI agent is allowed on the store. It reads public pages and the public catalog only.
