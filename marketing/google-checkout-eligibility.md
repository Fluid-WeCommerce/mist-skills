---
name: Google checkout eligibility
description: Sort the live catalog into what Google's in-ad and AI Mode checkout can sell (YouTube ads, AI Mode, Gemini) and what it can't, using Google's published exclusions, the Merchant Center connection and the Google Shopping listing review state, so ad spend goes to products a shopper can buy in a few taps.
icon: badge-check
category: marketing
---

# Goal

Google now lets shoppers buy straight from YouTube ads on phones and TVs in the US, and from AI Mode and Gemini, with checkout run by the Universal Commerce Protocol (UCP). The products shown come from the store's Google Merchant Center feed. Google's checkout does not sell everything: it leaves out subscriptions, installments, pre-orders, age-restricted goods, bundled services and digital goods. A product that is excluded, rejected in Merchant Center or missing a barcode either does not get the in-ad checkout or sends the shopper to a normal page. Tell {{company.name}} which live products are in good shape, which are excluded and why, and what to fix first. Today is {{today}}.

This skill only reads. It never edits a product, a listing or the Google connection, and it cannot see Google's own checkout eligibility flag, impressions or sales. Say that at the end.

# Rules

- Talk in plain words. Name products. No ids, paths or JSON in the chat.
- Google decides eligibility. Say "looks eligible" or "is probably excluded", never "will show" or "will be blocked".
- Google's exclusion list is Google's current published rule as of the UCP research date in `features/agent-friendly-storefronts/research/ucp.md`. If the user has newer Google wording, use theirs.
- Never guess a reason. If a field is missing, say it is missing.

# Steps

1. **Connection.** `fluid_api("/api/v202506/google/connection", "GET")`.
   - **404:** the store has never connected Google Merchant Center. Say so, say the fix is the Google channel in Fluid's sales-channel settings, and stop.
   - Otherwise read `status` and `last_error`. If `status` is not `connected`, or `last_error` is set, lead with that and quote `last_error`: nothing below is reliable until the connection is healthy.
2. **Pick the market.** Ask which country to check, default US (Google's in-ad checkout is US first). Use its ISO-2 code as `<ISO>`.
3. **Live catalog.** `fluid_api("/api/v202604/products?filter[country]=<ISO>&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]` until there is none. This lists live products only. Keep each product's `id`, `slug`, `title`, `in_stock`, `is_bundle` and `has_subscription_plans`. Tell the user the count before moving on.
4. **Look closer where it matters.** For every product with `has_subscription_plans` true or `is_bundle` true, and for up to 40 other products (the in-stock ones first), read `fluid_api("/api/v202604/products/<slug>", "GET")` and keep, per variant: `subscription_only`, `bar_code`, `keep_selling`. Stop at 100 detail reads and say how many products were not read closely.
5. **Google listings.** `fluid_api("/api/v202506/google/product_listings?page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]` until there is none. Keep `product_id`, `status`, `audit_status`, `google_review_status`, `last_synced_at` and `last_error`. A listing with `status` `deleted` counts as absent.
6. **Sort every live product into one group** (first match wins):
   - **Probably excluded: subscription only.** Every variant is `subscription_only`. Google leaves subscriptions out.
   - **Needs a check: bundle.** `is_bundle` is true. Google excludes "bundled services", not every product bundle, so ask the merchant whether this one is a physical kit or a service or enrollment pack.
   - **Not in Google.** No listing. Whether to sync a product is the merchant's choice; don't call it an error.
   - **Failed or stuck.** `status` `publish_failed`, `seller_deactivated`, `platform_deactivated` or `frozen`, or `audit_status` `audit_failed`. Keep `last_error` word for word.
   - **In review.** `audit_status` `auditing`. Flag any that has had no sync for more than 7 days.
   - **Limited.** `google_review_status` is `Limited`: selling with restrictions, so the merchant should open the Merchant Center diagnostics.
   - **No barcode.** Approved listing but at least one variant has an empty `bar_code`. Google's checkout feed uses barcodes (GTINs), and a missing one limits matching.
   - **Looks eligible.** Everything else.
   - Out-of-stock products go last within each group: an in-stock product Google can't sell is a lost sale, a sold-out one is not.
7. **Say what this cannot see.** The public product data does not show the Adults only flag, so age-restricted products are not sorted here, and digital goods and pre-orders have no marker either. Ask the merchant to name any such products and list them as probably excluded.
8. **Report.**
   - One line first: how many live products look eligible out of the total, and the single biggest gap.
   - A table of products that need attention, 25 rows at most, in group order above. Columns: product, group, reason in Google's or Fluid's words, who can fix it (merchant, catalog team, Google review). Say how many rows were left off.
   - A short "Advertise first" list: up to 10 in-stock products that look eligible and are approved, since those are the ones where a video ad can lead to a tap-to-buy.
   - One recommendation grounded in the counts, for example "12 of 40 live products are subscription only, so a YouTube ad for those will send shoppers to the normal page; lead with the one-time-purchase products."

# What this skill does not do

It does not apply to Google's UCP programme for the store, change which products are synced, edit barcodes or product flags, build or launch ads, or measure what shoppers do. It cannot see Google's own eligibility flag for a product. Say that plainly at the end.
