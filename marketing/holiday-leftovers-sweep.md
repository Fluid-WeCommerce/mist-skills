---
name: Holiday Leftovers Sweep
description: Find the holiday sales, struck-through prices and holiday wording still live after the season, and list what to end, keep or rewrite, without changing anything.
icon: eraser
category: marketing
---

# Goal

After the holidays a store often keeps selling as if it were still December: a promo code with no end date, a crossed-out "was" price left on a product, a home page that still promises delivery before Christmas. Shoppers and AI shopping agents read all of it as today's offer. It gives away margin and it breaks trust when the promise is wrong.

Find those leftovers for {{company.name}} and hand the merchant a short list: end, keep, or rewrite. This skill is read-only. It never ends a discount, edits a price or changes a theme. Today is {{today}}.

# Steps

1. **Agree what "holiday" covers.** Ask which season or sale just ended and roughly when it started. If the user does not say, use the 60 days before {{today}} and the words in step 4, and say you assumed that.
2. **Discounts still switched on.**
   - `fluid_api("/api/v2025-06/discounts?active=true&per_page=100&page=1", "GET")`, then the next pages until one returns fewer than 100.
   - For each, record `code`, `name`, `automatic`, `price_discount_type` with its amount or percent, `start_date_time`, `end_date_time`, `has_end_date`, `total_usage`, `source` and `country_codes`.
   - Put each in one group: **Looks seasonal and still running** (holiday word in the code, name or description, or started during the season with no end date), **Ended date passed but still active** (`end_date_time` before today: report it, do not claim it still applies at checkout), **No end date** (everything else without one), **Fine**.
   - A discount with a `source` other than `promo` is managed by an app or a subscription program: list it, and say not to edit it by hand.
   - This list does not include Subscription Pro discounts. Say so.
3. **Struck-through prices.**
   - `fluid_api("/api/v202604/company/products?filter[status]=active&filter[country]=<ISO>", "GET")` for the store's main country, following `meta.pagination.next_cursor` as `page[cursor]`. Stop at 200 products and say how many were not checked.
   - Keep products where `pricing.compare_at` is higher than `pricing.price`. Record title, price, compare-at, percent off and `updated_at`.
   - A compare-at price is not proof of a holiday sale. List it as **Check this**, and ask the merchant which ones belong to the season. `updated_at` moves on any edit, so do not read it as the date the price changed.
4. **Holiday wording on the live site.**
   - `fluid_api("/api/domains", "GET")` for the primary verified domain, or use `{{company.subdomain}}.fluid.app`.
   - `web_fetch` the home page and up to 10 product pages (their `canonical_url`), taking discounted products first.
   - Look for season words in the store's languages: for example Black Friday, Cyber Monday, Christmas, holiday, gift guide, New Year, stocking, "order by", "arrives before", and any date in the past next to "ends" or "until".
   - Quote each match exactly, with its page. A year-round "gift card" or a product whose own name includes a season word is not a leftover.
   - A fetch shows the page as delivered. Pop-ups and text added by scripts may be missed: say so.
5. **Find where the wording lives.** For each match, if a theme is open in the project, search its files for the quoted text and name the file. If it is not found, say it is probably set in the theme editor, a product description or an announcement, and do not guess which.
6. **Report.** Open with one sentence: N discounts, N struck-through prices and N pieces of holiday wording to look at. Then three tables:
   - Discounts: code or name, what it gives, started, ends, times used, recommendation (**End**, **Give an end date**, **Keep**, **Ask**).
   - Prices: product, price, compare-at, percent off, recommendation.
   - Wording: page, exact text, where it lives, suggested replacement.
   End with the three fixes to make first, and list what was not checked: other countries, emails and texts already scheduled, ads, marketplace listings and rep pages.
7. **Change nothing.** Tell the merchant where each fix is made (the Discounts page, the price editor, the theme editor). Ask whether to save the report to the workspace as `holiday-leftovers-sweep.md`, and write it only after they say yes.

# What this skill does not do

It does not decide whether a "was" price is lawful in a market, look at ad accounts or scheduled messages, or end anything on the merchant's behalf.
