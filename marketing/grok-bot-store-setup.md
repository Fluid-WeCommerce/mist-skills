---
name: Grok Bot Store Setup
description: Get a store ready for Grok Bot's merchant program, by checking each domain lets signed bot traffic in, preparing the catalog for the merchant portal, and listing the steps only the merchant can take.
icon: bot
---

# Goal

Grok Bot is a shopping agent that finds, recommends and buys products for people. Its merchant page (https://grok.com/bot-shopping-partner) asks a store to do three things: allow its signed requests through any CDN or bot manager, claim the site in the merchant portal with a work email, and add a product catalog. Get {{company.name}} ready for all three, and say plainly which steps only the merchant can do.

This skill reads public pages and the catalog. It never changes Fluid, a domain or a firewall, never signs in to the merchant portal, and never places an order.

Today is {{today}}.

# Steps

1. **Read the current requirements.** `web_fetch` `https://grok.com/bot-shopping-partner`. If it differs from the three steps above, follow the page and say what changed. If it cannot be read, say so and continue with the steps above, marked "not confirmed today".
2. **List the domains.** `fluid_api("/api/domains", "GET")`. Keep the domains whose `verification_status` is `verified` and that have no `redirection_domain_id`; add `{{company.subdomain}}.fluid.app`. Check at most 6 hosts, and say which were left out.
3. **Look for anything that would turn the agent away.** For each host, `web_fetch` `https://<host>/robots.txt` and the home page. Record the status of each. Flag:
   - a `Disallow: /` that applies to all agents, or a rule that hides product pages;
   - an error status, a challenge page or a captcha;
   - response headers that show a proxy or bot manager in front of the store (for example `cf-ray`), if the tool shows headers. Fluid does not require one, so it is the merchant's own, and its rules are theirs to change.
   A fetch from here is not a signed Grok Bot request. A clean result does not prove Grok Bot gets through, and a block here does not prove it is blocked. Say so.
4. **Prepare the catalog.** Page through `fluid_api("/api/v202604/company/products?filter[status]=active&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]`, up to 10 pages; say so if you stop there. For each product note title, description, price, currency, image, product page URL and stock if the response carries it. Do not fill a missing value with a guess.
5. **Check the feed Fluid may already publish.** `web_fetch` `https://<primary host>/feeds/openai-products.jsonl.gz` and record the status only. It is built in OpenAI's product feed format. Do not tell the merchant the portal accepts it: offer it as something to try if the portal takes a feed URL.
6. **Flag thin data:** no image, no price, no product URL, or a description under 40 words. Show the count and up to 20 products.
7. **Report** under these headings:
   - **Verdict** - one sentence: ready to submit, or what is missing.
   - **Domains** - host, robots.txt, home page, anything in front of it.
   - **Catalog** - products found, products with problems, whether the feed answered.
   - **Your steps** - (a) if a CDN or bot manager fronts the store, have its owner allow Grok Bot by its Web Bot Auth signature, using the `Signature-Agent` value and key directory shown on the merchant page, not by user agent, and leave other bot protection on; (b) claim the site in the merchant portal with a work email; (c) add the catalog in the format the portal asks for.
   - **Not checked** - everything this skill could not see.
   Ask whether to save the catalog rows as `grok-bot-catalog.csv` in the workspace; write it only after they say yes. If the portal later asks for other columns, rebuild the file from the same rows.

# What this skill does not do

It does not submit anything, edit DNS or firewall rules, or promise that Grok Bot will show or sell the products. To test the cart path, run **Agent Checkout Dry Run**. To see orders agents have placed, run **Agent Orders Report**: until Fluid names Grok Bot, its orders may appear under the host `cursorusercontent.com`.
