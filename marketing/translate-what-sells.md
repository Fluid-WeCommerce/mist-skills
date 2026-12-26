---
name: Translate what sells
description: Find the products, kits, pages and menus still showing in the default language to shoppers who chose another one, rank them by the sales they carry in the countries that read that language, and translate the top ones with a glossary you approve.
icon: languages
category: marketing
---

# Goal

Most shoppers would rather buy with product information in their own language, and many won't buy at all without it. In a direct-sales company the gap hurts twice: a rep in Quebec or Monterrey shares a product link, and the page still reads in English. Fluid's `fluid translations auto` fills gaps in whatever order it finds them. This skill fills them in the order that matters for {{company.name}}: the starter kits, best sellers and menus shoppers in that language actually see, ranked by the last 90 days of sales in the countries that read it. It drafts each translation with one glossary, so product names, ranks and plan words say the same thing everywhere, and saves only what you approve. Today is {{today}}.

# Rules

- **Read first, write only with approval.** Nothing is saved until the user approves a card. Every save is one `fluid translations set` command behind a `human_in_the_loop` card, at most 3 cards per turn, then END your turn and wait.
- **Translate text fields only.** Titles, descriptions, introductions, feature text, summaries and menu titles. Never send a price, slug, image, link or SKU, and never change the default-language text.
- **Legal and claim text is draft only.** Agreements, and any product text that states a health, earnings or results claim, are drafted and listed for a fluent reviewer and the company's compliance contact; this skill never saves them.
- **Write for the country, not the dictionary.** Use the regional version the country serves (`fr-CA` against `fr`, `es-MX` against `es`), local units, sizes, spelling and tone, and the glossary for every term. Never make a claim stronger or a promise bigger than the original.
- **Say it's machine-drafted.** Every card says the text was drafted by AI and hasn't been read by a native speaker unless the user says it has.
- **Plain words in chat.** Name products, kits, pages, languages and countries. No ids, paths or command names in what you show the user.

# Steps

1. **Pick the language.** Run `run_cli({ command: "fluid", args: ["translations", "languages", "--active"] })` for the languages {{company.name}} offers and its default, and `run_cli({ command: "fluid", args: ["countries", "offered-languages"] })` for which countries offer each one. If the user named a language, use it. Otherwise ask with `steps` which one to work on, listing each offered language other than the default with the countries that offer it. If only the default language is on, stop and say so: there is nothing to translate until another language is turned on, which is the user's call.

2. **List the gaps.** Run `run_cli({ command: "fluid", args: ["translations", "missing", "<iso>", "--published-only"] })`. Each type comes back with `missingCount` and its `missing` entries (`id` and the default-language `source` title). Keep products, enrollment-packs, categories, collections, pages, media, playlists, menu-items and labels. Note agreements separately for step 7. Leave theme and theme-sections to the `themes/languages` skill and say so in one line. If nothing is missing, say the language is complete for what shoppers can see and stop.

3. **Find the countries that read it.** From step 1, the countries that offer this language. If none limits it, use every country where the language is a main language: read `run_cli({ command: "fluid", args: ["countries", "atlas", "<ISO>"] })` for each country the company sells in and keep those whose main languages include it.

4. **Weigh each gap by sales.**
   - Map variants to products: page `fluid_api("/api/company/v1/products?per_page=50&page=<n>", "GET")` and for each missing product read `fluid_api("/api/company/v1/products/<id>", "GET")`, keeping each variant's `sku` against the product id.
   - List the last 90 days of orders in those countries: `fluid_api("/api/v202604/orders?filter[status]=completed&filter[country_isos]=<ISO,ISO>&filter[start_date]=<start>&filter[end_date]={{today}}&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]`. Work out `<start>` as 90 days before {{today}}. If there are more than 1,500 orders, use the most recent 1,500 and say so.
   - For each order read `fluid_api("/api/v202506/orders/<id>", "GET")` and add every line's `total_after_discounts` (or `total` when null) and `quantity` to its product through the SKU map. Lines with an unknown SKU are left out.
   - For each missing product, also read `fluid_api("/api/v2025-06/products/<id>/share_stats", "GET")` for how often reps shared it.
   - For each missing enrollment pack, read `fluid_api("/api/v202604/company/enrollment-packs/<id>", "GET")` and count it as carrying every sale of the products it holds.
   - Rank: enrollment packs and menu items first (every new rep or shopper sees them), then products by revenue, then by shares, then categories and collections that hold a top product, then pages, media and playlists by shares. Keep the top 25.

5. **Build the glossary.** Read three already-translated best sellers in this language with `run_cli({ command: "fluid", args: ["translations", "show", "products", "<id>", "--lang", "<iso>"] })` and note how product names, ingredients, ranks and words like autoship, starter kit and volume were rendered. If none is translated yet, propose: product and brand names stay in the original; plan words are translated the usual way for that country. Show the glossary as a short two-column table and ask the user, with `steps`, to approve it or correct it. Use the approved glossary for every draft and repeat it in the final report.

6. **Show the ranked list, then draft.** Show one table: rank, item, type, last-90-day sales in those countries, shares, and what's missing. Then draft the top items, 5 at a time. For each, read the source with `run_cli({ command: "fluid", args: ["translations", "show", "<type>", "<id>", "--lang", "<iso>"] })`, keep HTML tags and line breaks exactly, translate only the text, and show source and draft side by side in plain words.

7. **Agreements and claims.** For each agreement still missing in the language, and each item whose text makes a health, earnings or results claim, draft the translation, mark it "needs review by a fluent reader and your compliance contact", and leave it unsaved. List them in the final report.

8. **Save what's approved.** For each approved batch, raise `human_in_the_loop` (source `agent`, title `Save <language> translations for <n> items`, a fresh `suggestion_id` of `translate-what-sells:<iso>:<short random suffix>`), listing the items and saying they were drafted by AI. END YOUR TURN. When approved, save each item:
   - Short text: `run_cli({ command: "fluid", args: ["translations", "set", "<type>", "<id>", "--lang", "<iso>", "--set", "title=<text>", "--set", "description=<text>", "--yes"] })`. A menu item's id is `<menu id>/<item id>`; a label takes only `title`.
   - Long or HTML text: `write_file` a JSON object of field to text at `.mist-desktop/translations/<type>-<id>-<iso>.json`, then `run_cli({ command: "fluid", args: ["translations", "set", "<type>", "<id>", "--lang", "<iso>", "--file", ".mist-desktop/translations/<type>-<id>-<iso>.json", "--yes"] })`.
   - Read each one back with `translations show … --lang <iso>` and confirm the text is there.

9. **Report.** Close with: the language and countries, how many gaps there were and how many are left, the sales the translated items carried in the last 90 days, what was saved, what is drafted and waiting for review (agreements and claims first), the glossary, and the next 10 items on the list. Suggest running this again after the next product launch.
