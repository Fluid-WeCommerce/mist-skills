---
name: Shelf order refresh
description: Re-rank the products in your busiest categories and collections by what sells, earns and is in stock, apply the new order after approval, and check two weeks later whether it helped.
icon: arrow-down-wide-narrow
---

# Goal

Put the right products first on {{company.name}}'s shelves. Most visitors arrive from a rep's link on a phone and see only the first few products in a category or collection, so those places should go to products that sell, earn and can ship today, not to whatever was added last or ordered by hand a year ago. This skill proposes a new order for each category or collection, applies it only after the user approves, saves what it replaced, and on a later run measures whether the change helped and offers to undo it if it didn't.

# Rules

- **Read first, write only with approval.** Steps 1 to 6 change nothing except a snapshot file in the project. Each reorder in step 7 starts with one `human_in_the_loop` card, and you END YOUR TURN until the user clicks Approve.
- **Order only.** Reordering changes the display order and nothing else: no product is added, removed, published, unpublished or repriced.
- **Never feature what can't ship.** A product that is not active, has no stock in any warehouse, or has no price in the company's main market goes below every product that can be bought.
- **Respect the user's pins.** Products the user names as must-lead stay first, in the order given. Products under 30 days old keep at least their current place, so a launch isn't buried before it has sales.
- **One change per shelf, then wait.** Don't re-rank a shelf that was changed less than 14 days ago; measure it instead (step 8).
- **Talk in plain words.** Name products, categories and collections. No ids, paths or JSON in the chat.
- If a write is refused because the user turned on *Ask before making changes*, propose the exact title it returns with `human_in_the_loop`, END YOUR TURN, then retry the same call with `approval_id`. Never retry a refused write another way.

# Steps

## 1. Check for earlier runs

`list_dir(".mist-desktop/shelf-order")`. If the folder doesn't exist, this is the first run: go to step 2. For each snapshot file there, `read_file` it. A snapshot whose `applied_at` is 14 or more days before {{today}} and has no `verdict` is due for measuring: do step 8 for it first, then continue. Remember which shelves were changed less than 14 days ago and skip them below.

## 2. Pick the shelves

1. List categories with `fluid_api("/api/v202604/company/categories?filter[status]=active&page[limit]=100", "GET")` and collections with `fluid_api("/api/v202604/company/collections?page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]`.
2. If the user named a category or collection, use only that one. Otherwise open a `steps` panel listing the shelves with 4 or more products, busiest first (by the product counts you read), and let the user tick up to 5. Ask in the same panel for any products that must always lead, and any that must never lead (for example kits only reps may buy).

## 3. Read each shelf's current order

For a category, `fluid_api("/api/company/v1/categories/<id>", "GET")`; for a collection, `fluid_api("/api/company/v1/collections/<id>", "GET")`. Read `product_order`, the saved display order. Then read every member: `fluid_api("/api/v202604/company/categories/<id>/products?page[limit]=100", "GET")` (or `/collections/<id>/products`), paged by cursor. The order shoppers see is the products in `product_order` first, in that order, then every other member newest first.

## 4. Gather the numbers for each product

Use one window for everything: the 60 days to {{today}}, plus the last 14 days for momentum.

1. **Sales.** `fluid_api("/api/v202506/orders?status=completed&start_date=<60 days ago>&end_date={{today}}&page[limit]=100", "GET")`, paged by `meta.pagination.next_cursor`, then `fluid_api("/api/v202506/orders/<id>", "GET")` for each order's lines. Sum units and revenue per product for the 60 days and for the last 14. Read each order once and reuse it across shelves.
2. **Can it be bought?** `fluid_api("/api/v202604/company/products/<id>", "GET")` for `status`, publish date, variants, prices per market and images. Then `fluid_api("/api/inventory_levels?variant_ids=<comma-separated variant ids>", "GET")` and sum available units per product. A product that doesn't track stock counts as in stock.
3. **Margin.** For each variant, `fluid_api("/api/company/v1/variants/<id>", "GET")`; `variant_countries` carry `cost_of_goods_sold` and `price` per country. Where a cost is recorded, use gross profit (revenue minus units times cost) in place of revenue. Where none is, use revenue and say how many products had no cost.
4. **Rep shares.** `fluid_api("/api/v2025-06/products/<id>/share_stats", "GET")` for `shares_last_30_days` and `total_visits`.
5. **Store attention.** `fluid_api("/api/analytics/traffic/overview?period=last_30_days", "GET")`. Its `top_content` lists the ten most-visited resources with their `page_views`, `orders` and `revenue`. Note any product on this shelf that's in it with many views and few orders: it gets attention but doesn't convert, so lift it only if its sales justify it, and list it for the page fixes in step 6.

## 5. Rank

For each shelf, build the new order:

1. Must-lead products first, in the user's order.
2. Then every product that can be bought, sorted by 60-day gross profit (or revenue), highest first. Break near-ties (within 10%) by last-14-day units, then by rep shares in the last 30 days.
3. Products under 30 days old: place each at its rank or its current place, whichever is higher.
4. Must-never-lead products: no higher than just after the first 8.
5. Then products that can't be bought now (inactive, unpublished, sold out, or no price in the main market), in their current relative order.

Only the first 8 places really matter on a phone. If the new first 8 are the same products in the same order as today, report the shelf as fine and don't propose a change.

## 6. Show the proposal

For each shelf, show a short table of the first 8 places: today's product, the proposed product, and for each moved product one plain reason with its numbers ("42 sold in 60 days, 9 last fortnight; was 11th", "sold out in every warehouse; moves to the end until restocked"). Under it, list products that drew many visits but few orders (step 4.5) and products missing a second image or a description, as page fixes for the user; this skill doesn't change pages.

## 7. Apply, shelf by shelf

1. Before each write, save a snapshot with `write_file(".mist-desktop/shelf-order/{{today}}-<category|collection>-<id>.json", …)` holding: the shelf's kind, id and title, `previous_order` (the full visible order from step 3), `new_order`, `applied_at` (leave empty until applied), and `baseline`: units and revenue for the shelf's products over the 14 days to {{today}}.
2. Propose one `human_in_the_loop` card per shelf (source `"agent"`, a title such as `Reorder Skin Care: Glow Bundle first, 2 sold-out products to the end`, suggestion_id `shelf-order:<kind>:<id>:{{today}}`, and the first 8 places before and after in plain words as `description`). END YOUR TURN.
3. After Approve: `fluid_api("/api/company/v1/categories/<id>/reorder_products", "PATCH", { "product_ids": [<every member id, in the new order>] })`, or `/api/company/v1/collections/<id>/reorder_products` for a collection. Always send every member, not just the first 8.
4. Read it back with the same GET as step 3 and confirm `product_order` starts with the new first 8. Then set `applied_at` to {{today}} in the snapshot with `edit_file`. If the call was refused, leave the snapshot without `applied_at`, say what came back in plain words, and move to the next shelf.

## 8. Measure a past change (later runs)

For a snapshot due for measuring: compare units and revenue for the shelf's products over the 14 days after `applied_at` with its `baseline`, reading orders as in step 4.1. Also show the store's total units over both windows, so a store-wide rise or dip isn't credited to the shelf. Call it:

- **Helped** if the shelf's products grew clearly faster than the store (by 10% or more relative to it): keep it.
- **No clear change** if within 10% either way: keep it, and say a longer window may tell.
- **Hurt** if they fell 10% or more relative to the store: offer to put the old order back with one `human_in_the_loop` card (suggestion_id `shelf-order-undo:<kind>:<id>:{{today}}`), then send `previous_order` to the same reorder call and read it back.

Write the verdict and its numbers into the snapshot with `edit_file`. Say plainly that before-and-after is not a controlled test: a promotion, a launch or a season can move the numbers too.

# Report

End with one short summary: the shelves changed, the shelves already in good order, the sold-out products moved down and when to look again, the page fixes worth doing first, and the date to run this skill again to measure (14 days from {{today}}).
