---
name: AI Crawler Access Check
description: Read the robots.txt on every domain this store answers on and report which AI search and shopping bots (ChatGPT, Claude, Perplexity, Google, Meta) are allowed in, which are blocked, and which rules would hide product pages from them.
icon: bot
---

# Goal

AI assistants recommend stores they can read. They use three kinds of bots: training bots, indexing bots that build a search index, and retrieval bots that fetch a page when a shopper asks. A merchant who blocks the indexing and retrieval bots (often by pasting an old robots.txt template, or through a CDN or firewall rule) stops showing up in ChatGPT, Claude, Perplexity and Meta AI answers. Blocking training bots is a separate choice the merchant may make on purpose.

Fluid storefronts publish a robots.txt that allows every crawler. This skill checks that what {{company.name}}'s domains actually serve still says that, and explains any rule that would keep an AI bot away from product pages. It is read-only: it never edits a domain, a theme or a file. Report only what the responses show. Do not quote traffic or conversion figures. Today is {{today}}.

# Steps

1. **List the domains the store answers on.**
   - `fluid_api("/api/domains", "GET")` - the custom domains. Keep those whose `verification_status` is `verified`; list the rest as "not live, not checked" with their status. Skip a domain that has a `redirection_domain_id` (it redirects; the target is checked instead).
   - Add `{{company.subdomain}}.fluid.app`. If the user names a domain, check that one first.
   - Check at most 6 hosts. Say how many were left out.
2. **Fetch robots.txt for each host.** `web_fetch` `https://<host>/robots.txt`. Record the status. Flag:
   - **Missing or not text:** a 404, or an HTML page instead of plain text. A disabled storefront answers 404 on purpose: say that is a possible cause, and do not call it a bug.
   - **Blocks everyone:** a `User-agent: *` group with `Disallow: /`.
3. **Read the rules for each bot.** A bot follows only the most specific group that names it and ignores the `*` group. For each bot below, find its own group, or fall back to `*`, and say Allowed, Blocked or Partly blocked (name the paths):
   - **Search and retrieval bots (should normally be allowed):** `OAI-SearchBot`, `ChatGPT-User`, `Claude-SearchBot`, `Claude-User`, `PerplexityBot`, `Perplexity-User`, `Googlebot`, `Bingbot`, `meta-webindexer`, `meta-externalfetcher`.
   - **Training bots (the merchant's choice; report, do not judge):** `GPTBot`, `ClaudeBot`, `Google-Extended`, `Applebot-Extended`, `meta-externalagent`, `CCBot`.
   - Note any `Content-Signal` line as written.
4. **Find rules that hide the shop.** For each host, flag a Disallow that covers product, collection or sitemap pages (for example `/products`, `/collections`, `/*?*sort=` is fine, `/shop` is not), a Disallow on `*.css` or `*.js`, and a missing `Sitemap:` line. Ordinary junk-path rules (`/cart`, `/checkout`, `/account`, `/search`) are expected: list them, do not flag them.
5. **Check the sitemap the file points to.** `web_fetch` the `Sitemap:` URL. Record the status and whether it lists product URLs. Do not read every page.
6. **Confirm there is something to find.** `fluid_api("/api/v202604/company/products?filter[status]=active&page[limit]=5", "GET")`. If the store has no active products, say so: open doors in front of an empty catalog are not ready.
7. **Output** these headings, in this order:
   - **Verdict** - one sentence: of N hosts checked, how many let every search and retrieval bot in.
   - **By host** - a table: host, robots.txt status, search and retrieval bots allowed (n of 10), training bots blocked (n of 6), sitemap, product pages reachable. Use Yes / No / Error with the status code.
   - **Fix first** - at most 5 rows: host, the exact rule or missing file, which bots it affects, who fixes it (merchant: a custom file or edge rule they added; Fluid support: a live domain that serves no robots.txt or serves HTML).
   - **Not checked** - what a robots.txt check cannot see: a CDN, firewall or bot-protection rule that blocks a bot by its address or user agent regardless of this file, and whether any one assistant actually cites the store. Suggest the merchant check their CDN or firewall settings if the file is clean but AI visits are low, and point to **AI assistant traffic** to see how many visitors the assistants really sent.
   End by asking whether the user wants the findings written up as a note for Fluid support or for the merchant's web team. Write nothing to Fluid.

# What this skill does not do

It does not edit robots.txt, domains or themes, change a CDN or firewall, tell the merchant whether to block training bots, or test whether a bot can really fetch a page. For personal shopping agents' entry files, use **Agent Door Check**.
