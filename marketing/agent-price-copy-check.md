---
name: Agent Price & Copy Check
description: Read the store's live product prices and descriptions the way a shopping agent ranks them, and list the products priced just over a round budget line, described with vague praise instead of numbers, or pushed with fake urgency, so you can decide what to change.
icon: tag
---

# Goal

When a shopper asks an AI assistant for "a gift for dad under $100", the assistant sees a title, a description, a price and a few reviews, not the store's design. Reported tests of shopping agents say three things about that view: a price just over a round budget line may never be shown, a description with real numbers ("chosen by over 10,000 customers") is worth more than vague praise ("a popular choice"), and urgency lines like "only a few left" are worth little and put some agents off. These come from a social post summarizing research, not from Fluid data, so treat them as things to test, not rules.

This skill reads {{company.name}}'s live catalog and lists where the products fit those three patterns. It is read-only: it never edits a product, price or description, and it never claims what any given agent will do. Today is {{today}}.

# Steps

1. **Read the catalog.** `fluid_api("/api/v202604/products?country=<ISO>&page[limit]=50", "GET")`: the public catalog, live products only. Use the store's main country unless the user names one. Follow `meta.pagination` for up to 4 pages. Keep each product's `title`, `slug`, `pricing.price`, `pricing.currency_code`, `pricing.compare_at`, `pricing.subscription_price` and `in_stock`. If `pricing` is null, skip the product and count it. If the store has no live products, say so and stop.
2. **Read the descriptions.** For the 15 products with the highest price (or the ones the user names), `fluid_api("/api/v202604/products/<slug>?country=<ISO>", "GET")` and keep `description`. Say how many products you read in full.
3. **Price lines.** Flag a product when its price is above a round line and within 12% of it. Use the lines 25, 50, 100, 150, 200 and 250 when the currency is USD, CAD, AUD, EUR or GBP; for any other currency, say the lines are not defined and skip this check. Example: 104.00 is over the 100 line by 4%. Note when `subscription_price` or `compare_at` puts the same product under the line, since an agent may read either. Do not suggest a new price. Say only which line the product sits over and by how much.
4. **Vague praise.** In each description read, flag praise with no figure behind it: words such as "popular", "best-selling", "top-rated", "loved by", "recommended by experts", "premium", "high quality" with no number, count, rating, certification or named source in the same sentence. Quote the sentence. Do not write a replacement number: a missing figure is the merchant's to supply.
5. **Urgency lines.** Flag descriptions that contain urgency wording such as "only a few left", "selling fast", "limited time", "hurry", "last chance". If `in_stock` is true and the text claims scarcity, mark it **unverified scarcity**. This skill cannot see stock counts. Say that.
6. **Output** these headings, in this order:
   - **Verdict**: one sentence: of N live products checked, how many sit just over a price line, how many descriptions use vague praise, how many use urgency wording.
   - **Just over a line**: a table: product, price, the line, percent over, whether a subscription or compare-at price is under the line. At most 15 rows, nearest to the line first.
   - **Praise without numbers**: product, the quoted sentence, what kind of figure would back it (a count, a rating, a named source). At most 10 rows.
   - **Urgency wording**: product and the quoted text. At most 10 rows.
   - **Not checked**: products beyond those read, variant-level prices, other countries and currencies, reviews, and what any specific agent does with these. Say that the patterns come from reported tests, not from this store's data.
   End by asking whether the user wants the lists written up as a note for the merchandising team. Write nothing to Fluid.

# What this skill does not do

It does not change prices, descriptions or products, set discounts, measure agent traffic, or tell the merchant that a change will win more agent recommendations. For how pages read without scripts, use **Agent Page Read**. For whether the feed is ready for ChatGPT, use **ChatGPT readiness fixes**.
