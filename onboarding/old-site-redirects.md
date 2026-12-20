---
name: Old Site Redirects
description: When a store moves onto Fluid, map every address from its old site to the closest Fluid page, set up permanent redirects for the ones that changed, and prove each old link now lands on the right page.
icon: signpost
---

# Goal

When {{company.name}} moves its store onto Fluid, product, category and page addresses change. Search engines, old emails, bookmarks and years of links that reps shared still point to the old addresses. Each one that now shows an error page loses a visitor, and search engines start dropping the page. This skill builds a redirect map from every old address to its closest Fluid page and shows it to the user. It saves only the redirects the user approves, then fetches every old address again to prove where it lands.

Run it before the domain moves to Fluid if the old site is still up, and again in the first weeks after. Re-running it is safe: a sitemap route is keyed on its path and country, so saving the same redirect twice changes nothing. Today is {{today}}.

# Rules

- **Read first, write only with approval.** Steps 1 to 5 change nothing. Step 6 saves only the rows the user approved.
- **Closest page, never a catch-all.** Each old address goes to the page that replaced it, or the closest category. Search engines treat a redirect to the home page as a missing page, so never send a batch of old addresses there. An address with no good match stays unmatched and is listed. A missing page is the honest answer for content the company dropped.
- **Permanent means 301.** Every redirect this skill saves uses `redirect_status_code` 301. A new sitemap route saved without it answers 302.
- **Point at the final page.** If the old site already redirected an address (from an earlier redesign), map the original address straight to its Fluid page. Never chain one redirect into another.
- **Never change a Fluid slug** to match an old address after the store is live. Reps' shared links use the Fluid address. Before launch, offer it only for a product that has no shares yet (step 4).
- Say what the evidence shows. Don't claim rankings, search volume or traffic you can't see.

# Steps

## 1. Collect the old addresses

Ask for the old site's address if the user hasn't given it, and whether they have a list of old addresses from their analytics or Google Search Console (a CSV or text file in the project). A list that covers 12 months catches seasonal pages that the sitemap no longer shows.

Gather addresses from every source you have, then dedupe:

- **The old sitemap.** `web_fetch` `https://<old host>/robots.txt` and follow each `Sitemap:` line. Otherwise fetch `https://<old host>/sitemap.xml`. Follow sitemap indexes into their child sitemaps. Stop at 5,000 addresses and say how many were left out.
- **The user's file.** `read_file` it and take the address column.
- **The import record.** If the project has `id-mapping.json` from **Fluid Product & Admin Import**, read it. Each product's `source_url` maps exactly to its `fluid_slug`, so you don't need to guess those.
- **Old redirects in Fluid.** `fluid_api("/api/redirects?per_page=100&page=N", "GET")` lists redirects saved the older way, which the Sitemap page doesn't show. Keep them for step 5.

Normalize each address to its path: drop the host and any trailing slash, and lower-case it unless the old site was case-sensitive. Keep any query string apart. A sitemap route matches a path, not a query string, so old addresses that only differ by query (such as `?itemcode=123`) go to **Can't redirect** with that reason.

If the old site still answers, `web_fetch` each address you can't match from its path alone. Read the page's title, its canonical link and any SKU, and note the status. An address that already redirects on the old site gets its final address recorded.

## 2. Read what Fluid serves now

- **Every storefront address:** `fluid_api("/api/v2025-06/sitemap?fetch_all=true", "GET")`. Each entry has the `url`, the resource behind it (`default_resource.title`), and whether it is `active` and `indexable`. If it answers 413 (more than 10,000 addresses), page with `page` and `per_page=100`. Note that storefront addresses include the company's credit prefix (for example `/home/products/...`).
- **Resources to match against:** `fluid_api("/api/v202604/company/products?filter[status]=active&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]`, for each product's `title`, `slug`, `sku` and `canonical_url`. Do the same for `categories`, `collections`, `pages` and `posts` under `/api/v202604/company/`.
- **Redirects already saved:** `fluid_api("/api/theme_region_rules?per_page=100&page=N", "GET")`. A rule with `redirect_type` `redirect` is a redirect. Note its `route_path`, `region_code`, `redirect_url` and `redirect_status_code`.
- **The theme the rules belong to:** `fluid_api("/api/application_themes/active", "GET")`. Sitemap routes attach to a theme. If the company will publish a different theme at launch, ask which one, and send its id as `application_theme_id` in step 6.
- **The live host:** `fluid_api("/api/domains", "GET")`. Use the `primary` verified domain, or `{{company.subdomain}}.fluid.app` before the domain moves.

## 3. Test each old address on Fluid

For each old path, `web_fetch` `https://<live host>/<path>` and record the status. `web_fetch` follows redirects and reports the final status.

- **Already fine:** answers 200, and the page is the right one (its title matches the old page or the mapped resource). Nothing to do.
- **Wrong page:** answers 200 but shows a different page, such as the home page for a product address. Map it like a missing one.
- **Missing:** answers 404 or another error. Map it in step 4.

Test at most 500 addresses per run, starting with any traffic the user's file shows, then products, categories and collections, then pages and posts. Say how many are left for the next run.

## 4. Map each missing address

Find the closest live Fluid page, in this order, and record how you matched it:

1. **Import record:** `id-mapping.json` gives the Fluid slug for this source URL. Mark the match exact.
2. **Same handle:** the last part of the old path equals a Fluid slug of the same kind (product to product, collection to collection). Mark it exact.
3. **Same SKU or title:** the old page's SKU or exact title matches one live product. Mark it strong. Two or more matches are ambiguous and the user picks one.
4. **Closest category:** for a product that wasn't carried over, the category or collection its old page belonged to. Mark it fallback and say why.
5. **No match:** leave it unmatched with the reason.

Old blog posts map to posts with the same title. Policy, about and contact pages map to their Fluid counterparts.

Then decide how each match is served:

- **Redirect:** a path outside Fluid's built-in routes (an old blog path, `/shop/<x>.html`, `/Shopping/...`) takes a redirect for every country. Fluid builds the target with `canonical_url` from the resource.
- **Built-in path:** a path that starts with `products/`, `pages/`, `collections/`, `categories/`, `media/`, `enrollments/` or `libraries/`, or is `shop`, `join` or the home page, can't take a catch-all redirect. Fluid answers 422. Offer one of two options:
  - **Before launch only:** set the Fluid product's slug to the old handle, if `fluid_api("/api/v202604/company/products/<id>/shares", "GET")` shows nobody has shared it yet. The old address then serves the page directly.
  - **Otherwise:** a redirect for each country the company sells in, from `fluid_api("/api/company/v2026-10/markets/countries", "GET")`. Step 7 checks that it works.

Write the whole map to `redirect-map.csv` in the project with these columns: old address, status on Fluid, match type, target page, target address, how it will be served, and note. Lead with the rows that need a decision.

## 5. Clean up what is already there

From step 2, list:

- **Temporary redirects** (302) on addresses that are gone for good. Offer to make them 301.
- **Chains:** a redirect whose target itself redirects. Offer to point it at the final page.
- **Dead targets:** a redirect whose target now answers 404. Offer a new target from step 4.
- **Old-style redirects** from `/api/redirects` that still matter. Offer to save each one again as a sitemap route so the Sitemap page shows it. Leave the old record in place.

## 6. Get approval, then save

Show the user:

- One line: X old addresses checked, Y already fine, Z to redirect, W can't redirect.
- The rows that need a decision (ambiguous, fallback, built-in path, slug change), one table.
- The count of exact and strong matches ready to save, with five examples.

Ask the user to approve the redirect list, edit rows in `redirect-map.csv`, or approve only the exact matches. Save only what they approve.

For each approved redirect, call:

```
fluid_api("/api/theme_region_rules", "POST", {
  "theme_region_rule": {
    "route_path": "<old path, no leading slash>",
    "region_code": "default",
    "route_kind": "non_credit",
    "redirect_type": "redirect",
    "redirect_url": "<target canonical_url>",
    "redirect_status_code": 301,
    "description": "Old site redirect, {{today}}"
  }
})
```

Add `application_theme_id` when step 2 named a launch theme. For a built-in path with country redirects, send the same body once per country with `region_code` set to that country's code. A 201 means a new route; 200 means it was already there and is now updated. A 422 means Fluid refused the path: record the reason on the row and move on. To fix an existing rule from step 5, `fluid_api("/api/theme_region_rules/<id>", "PATCH", {"theme_region_rule": {"redirect_status_code": 301}})`, or send the new `redirect_url`. To pin a slug before launch, `fluid_api("/api/v202604/company/products/<id>", "PATCH", {"product": {"slug": "<old handle>", "custom_slug": true}})`, one product at a time.

If the user turned on Ask before making changes, each write is refused with its card title. Propose it with `human_in_the_loop` (source `"agent"`, that title exactly, a fresh `suggestion_id` of the form `"fluid-api:<random>"`), at most 3 cards per turn, then END YOUR TURN and continue after the approvals.

## 7. Prove it

Wait a minute for the storefront to pick up the rules. Then `web_fetch` every old address you saved, on the live host, and check that it answers 200 and lands on the target page (its title matches). Read each saved rule back with `fluid_api("/api/theme_region_rules?route_path=<path>", "GET")` and confirm it says 301.

Mark each row in `redirect-map.csv` as proven, failed (with the status you saw) or not tested. If country redirects on a built-in path didn't take, say so plainly and list those addresses for the user's storefront team. Don't keep retrying.

# Output

Use these headings, in this order:

- **Verdict:** one sentence: of N old addresses, how many now land on the right page, and how many still lead nowhere.
- **Saved:** the count of redirects saved and proven, with five examples (old address → new page).
- **Needs a decision:** ambiguous matches, fallback matches and built-in paths, as a table.
- **Can't redirect:** query-string addresses and addresses with no match, with the reason. Say that a missing page is fine for content the company no longer sells.
- **Cleaned up:** temporary redirects made permanent, chains shortened, dead targets fixed.
- **Next:** run this again a week after the domain moves and once a month for three months. Keep the redirects for at least a year, and longer while old addresses still get visits. If the company uses Google Search Console, submit the Fluid sitemap there after the move.

Everything is written in plain words for the user. In the chat summary, name pages by title and addresses by path, with no ids or API paths. The CSV holds the detail.

# What this skill does not do

It doesn't move domains or change DNS, edit theme code, delete redirects, retire products, or touch rep sites. It doesn't see search rankings or which old links other sites hold. Those come from the user's own search-engine and analytics reports, which it reads when the user gives them.
