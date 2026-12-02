---
name: Affiliate URL standardization
description: Rewrite every storefront link in the active theme to the shared /home/ credit — replacing {{username}}, share_guid/affiliate_guid outputs, hardcoded guid segments, credit-less paths and absolute links to the store's own host.
icon: link
---

# Goal

In the active theme project, build every storefront link with the shared credit `home`, the way Rails builds its own links:

```
/home/<rest-of-the-path>
```

Storefront pages are cached once and served to every visitor, so the page itself never names a rep. Rails renders its links as `/home/...` (`{{ product.url }}`, `{{ collection.url }}`, `{{ company.shop_page_url }}`, menu `item.url`). In the browser, FairShare swaps the leading `home` of the page's links for the rep the visit came in with, so `/home/products/x` becomes `/<rep>/products/x` and a copied address keeps the rep's credit. A visit without a rep keeps `/home/...`.

These rules cover only links to the store's own Fluid storefront pages. Links to other websites keep their full `https://` address and are never rewritten. So the rules are:

- **Prefer the drop or helper URL** when one exists: `{{ product.url }}`, `{{ collection.url }}`, `{{ enrollment_pack.url }}`, `{{ post.url }}`, `{{ company.shop_page_url }}`, `{{ company.join_page_url }}`, menu `{{ item.url }}`. They already render `/home/...`.
- **Otherwise write `/home/...`** as a path on the store's own host: `href="/home/shop"`, `"url": "/home/enrollments/affiliate-enrollment"`.
- **Never put a rep in the path.** No `{{username}}`, `{{ share_guid }}`, `{{ affiliate_guid }}`, `__fluid_affiliate_username__` or guid segments. On a cached page these render as the placeholder `__fluid_affiliate_username__`, which only JavaScript fills in, so crawlers, link previews, `src` attributes and inline scripts see the placeholder.
- **Never drop the credit segment.** `/shop`, `/products/x` or `https://<store>.fluid.app/shop` have no credit, so the rep is lost on click.

# What to replace

1. **A rep variable used as the URL prefix** — `{{username}}`, `{{ username }}`, `{{ share_guid }}`, `{{ affiliate_guid }}` (any spacing), or the literal `__fluid_affiliate_username__`, in the first path segment of a storefront link → `home`:
   - `href="/{{ username }}/shop"` → `href="/home/shop"`
   - `"url": "/{{username}}/products/make-3-breakthrough"` → `"/home/products/make-3-breakthrough"`
   - `href="/{{ username }}"` (store home) → `href="/home"`
   - Liquid default-filter fallbacks: `| default: '/{{username}}/join'` → `| default: '/home/join'`. Fix them alongside the schema `default` they mirror.

2. **Hardcoded guid/ID segments used as the URL prefix** — a numeric or short-hex segment right after the leading slash, followed by a storefront path:
   - `/85e354/shop` → `/home/shop`
   - `/506/pages/enrollment-page` → `/home/pages/enrollment-page`
   - `/5c72f2/collection/shop-rose-cole` → `/home/collections/shop-rose-cole`
   - `/005d8d/products/somanight-2092` → `/home/products/somanight-2092`

   Storefront path segments that identify these links: `shop`, `products`, `product`, `collections`, `collection`, `pages`, `page`, `categories`, `category`, `posts`, `post`, `blog`, `media`, `libraries`, `enrollments`, `join`. When the segment is singular (`collection`, `product`, `page`, `category`, `post`), also switch it to the plural route from [Supported paths](https://docs.fluid.app/themes/supported-paths) (`/5c72f2/collection/shop-rose-cole` → `/home/collections/shop-rose-cole`).

3. **Storefront paths with no credit segment** — a path that starts directly with one of the storefront segments above → add `/home`:
   - `href="/shop"` → `href="/home/shop"`
   - `href="/shop?sort=popular"` → `href="/home/shop?sort=popular"`
   - `"url": "/products/somanight-2092"` → `"/home/products/somanight-2092"`
   - `| default: '/shop'` → `| default: '/home/shop'`

4. **Links to the store's home page** — `href="/"`, `{{ company.home_page_url }}` and `{{ routes.root_url }}` render `/`, which has no credit → use `/home`:
   - `<a href="{{ company.home_page_url }}" class="logo">` → `<a href="/home" class="logo">`
   - `{% assign logo_link = company.home_page_url | append: affiliate_guid %}` → `{% assign logo_link = '/home' %}`

5. **Absolute links to the store's own host** — only `https://<subdomain>.fluid.app/...` or the company's own custom domain, pointing at a Fluid storefront path → the relative `/home/...` path. Never turn a link to another website into a path. FairShare only rewrites links on the page's own host, and a store can be served from more than one host:
   - `https://acme.fluid.app/shop` → `/home/shop`
   - `https://acme.fluid.app/home/products/x` → `/home/products/x`

6. **Liquid logic that tests a rep variable to build these URLs** — drop the branch and build the `/home/...` link unconditionally. `{% if affiliate_guid != blank %}` around a link is always true on a cached page, because the variable renders the placeholder.

# Leave exactly as-is (do NOT change)

- **The cart:** it is always `/cart`, never credit-prefixed. Rewrite `/85e354/cart`, `/{{ username }}/cart` and `/home/cart` to plain `/cart`.
- **Links that are already `/home/...`** or come from a drop or helper URL.
- **Routes outside the credit:** `/home/blog/<slug>` (the canonical blog post address), `/home/sites...`, `/my/...`, `/accounts...`, `/auth...`, `/search`, `/s/...`.
- **`data-fluid-affiliate-href="my_site_url"`** and the `<fluid-affiliate-*>` elements. They link to or show the rep through FairShare on purpose.
- **`{{ username }}` outside a URL**, for example in text. Prefer `<fluid-affiliate-name>` for names, but this skill only fixes links.
- **JS/SDK field names and property reads.** The parameter key `share_guid:` in `FairShareSDK.lookupAffiliate({ share_guid: ... })` and property access like `newAffiliateData.share_guid` are API contract names.
- **External URLs on other domains**: they keep their full `https://` address, even when the path contains `/home/` or `/shop`. Also leave asset/CDN paths, anchor links (`#...`), `mailto:`/`tel:` links.
- **Code comments describing URL shapes** — documentation, not links.

# Process

1. **Search** the theme with `list_dir` + file search across `*.liquid` and `*.json`:
   - rep variables in URL prefixes: regex `["'(=]/\{\{\s*(username|share_guid|affiliate_guid)\s*\}\}` and `__fluid_affiliate_username__`
   - guid-like prefixes: regex `["'(=]/([0-9]{2,6}|[0-9a-f]{4,8})/(shop|products?|collections?|pages?|categor(y|ies)|posts?|blog|media|libraries|enrollments|join|cart)`
   - credit-less storefront paths: regex `["'(=]/(shop|join|products?|collections?|pages?|categor(y|ies)|posts?|blog|media|libraries|enrollments)([/?#"']|$)`
   - home page links: `href="/"`, `company.home_page_url`, `routes.root_url`
   - absolute own-host links: regex `https?://[a-z0-9-]+\.fluid\.app/` plus the company's custom domains
2. **Apply the replacements** above with `edit_file`, one file at a time. Preserve surrounding formatting; change only the URL prefix.
3. **Verify**: re-run every search from step 1 and confirm zero remaining matches in URL positions. Report:
   - every file changed, with a count of replacements per class (rep variable / guid / no credit / home page / absolute host / logic / cart),
   - every occurrence intentionally left, with the reason (cart, excluded route, SDK key, external domain, text, comment, asset path).
