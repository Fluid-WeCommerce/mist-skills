---
name: Partner scorecard
description: Score every outside partner (affiliates, brand partners, professional referrers, creators who aren't reps) on what they really brought in over a window — sales from their credit and codes, how many buyers were new, how many already belonged to a rep, and what is left after their discount and fee — and say who to grow, fix or end.
icon: handshake
---

# Goal

Score each outside partner at {{company.name}} as of {{today}} and answer one question: **is this partner bringing us customers we wouldn't have had, at a price worth paying?**

Partners are anyone the company rewards for sending sales who isn't part of the field: affiliates or brand partners on their own member type, practitioners, gyms, salons and coaches with a referral code, and creators or influencers with a code or a credited account. Partner dashboards usually count every order a partner touched. That overstates them in direct sales: a partner code used by a customer a rep already serves is a discount on a sale the company would have made anyway, and it can take that sale away from the rep.

At the end the user has:

1. One table of partners, each with sourced sales, new-customer share, repeat buyers, overlap with reps' customers, discount given, partner cost, net after both, and cost per new customer.
2. A verdict for each partner (grow, fix, watch or end) with the reason in plain words.
3. A dated record in the project, so next quarter's run shows who moved.

This skill only reads. It changes no code, credit or member. Fixes to a code go through **Promo code leak check**, credit questions to whoever runs the comp plan.

# Rules

- **Count a sale for a partner only when their credit or code is on the order.** An order that carries both counts once. Help with no trace on the order is not counted.
- **Never add amounts in different currencies.** Use the `*_in_base` figures, which are in the company's base currency.
- **Leave out orders that didn't happen:** status `draft`, `cancelled` or `failed_payment`. Say how many you left out.
- **Partner costs come from the user.** Fluid doesn't hold what the company pays non-rep partners outside commissions. Without a figure, show the net after discount only and say so.
- **Estimates are estimates.** When a window is sampled or a buyer's history is cut short, say so next to the number.
- **Talk in plain words.** Name partners, codes and dates. No ids, paths or JSON in the chat.
- If a read is refused, say in plain words which part you couldn't check and carry on with the rest.

# Steps

## 1. Load the last run and find likely partners

Run these in parallel:

1. `list_dir` on `partners/` in the active project. If there is an earlier record, read the newest `scorecard-<date>.json` with `read_file`: the partner list, their member types and codes, partner costs, and each partner's figures last time.
2. `fluid_api("/api/v2025-06/member-types", "GET")`. Partner types are usually ones with `rep_eligible` true and `system_defined` false whose name says affiliate, partner, ambassador, professional, creator or influencer.
3. Page through `fluid_api("/api/v2025-06/discounts?active=true&source=promo&per_page=100&page=<n>", "GET")`, incrementing `page` while `meta.pagination.total_pages` is greater than the current page. Likely partner codes are named after a person or business, or have a `description` naming one, rather than a season or offer (`SUMMER20`, `WELCOME10`). Note `total_usage`, the discount, and `customer_filter`.

## 2. Confirm the partners (one `steps` panel)

Open one `steps` panel titled `Partner scorecard for {{company.name}}`, prefilled from the last run when there is one, then END YOUR TURN and wait for the answers.

1. `partner_types` — multi_select (mode `opt_out`): member types that are partners, with the likely ones pre-checked. Description: the number of active members in each.
2. `partner_codes` — multi_select (mode `opt_out`): active codes that belong to partners, with the likely ones pre-checked. Description: what each gives and its uses so far.
3. `code_owners` — text_input, `skippable: true`: "Which partner owns each code, if it isn't obvious from its name (for example `GLOWSTUDIO = Glow Studio`)?"
4. `window` — single_select: `last_90_days` (default), `last_30_days`, `last_180_days`.
5. `partner_costs` — text_input, `skippable: true`: "What do you pay partners beyond their code discount? A fee or a share of sales, per partner or for all (for example `all 10%`, `Glow Studio $500/month`)."
6. `overlap_limit` — single_select: `20%` (default), `10%`, `33%`. The share of a partner's buyers who already belong to a rep above which it counts as a field conflict.

## 3. List the partners

1. For each chosen type, page through `fluid_api("/api/v2025-06/members?filter[member_type_slug][]=<slug>&filter[active]=true&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]`. Keep each member's id, name and when they joined.
2. Add each chosen code as a partner, joined to a member partner when `code_owners` or the code's name ties them together.
3. More than 150 partners: score the 150 with the most sales in step 4 and say how many were left out.

## 4. Sourced sales

**Credited partners:** for each member partner, page through `fluid_api("/api/v2025-06/reps/<member id>/credited_orders?start_date=<window start>&end_date={{today}}&per_page=100&page=<n>", "GET")`. Keep each order's id, number, status, `amount_in_base`, `discount_in_base`, customer and date. The `meta` also carries `total_amount_base` and `total_cv` for the window: use them to check your sum, remembering they include orders you left out for status.

**Code partners:** list the window's orders with `fluid_api("/api/v202604/orders?filter[start_date]=<window start>&filter[end_date]={{today}}&page[limit]=100", "GET")`, passing `meta.pagination.next_cursor` back as `page[cursor]` until it is null. List rows carry no codes, so read each with `fluid_api("/api/v202506/orders/<id>", "GET")` and keep those whose `discount_codes` include a partner code. Tell the user the count before the detail reads when it is over 300. Above 1,500 orders, read the newest 1,500 and say the code figures are a sample. Skip orders you already hold from a credited partner: read them once.

For every kept order you now have: `amount_in_base` (collected), `discount_in_base` (discount given), `total_cv`, the `customer`, the credited `rep` and the `created_at` date.

## 5. New buyers, repeat buyers and field overlap

For each distinct buyer across all partners (at most 600; past that, take a random 600 and say so):

1. `fluid_api("/api/v202506/customers/<customer id>/orders?page[limit]=100", "GET")`. The buyer is **new** if they had no order that went through before their first partner order in the window. They are a **repeat buyer** if they placed another order that went through after it, with or without the partner.
2. `fluid_api("/api/customers/<customer id>", "GET")` for `attributable_rep`. The buyer **already belonged to a rep** when an attributable rep is set who isn't the partner, or when an earlier order was credited to a rep who isn't the partner.

## 6. Work out each partner's numbers

| Figure | How |
|---|---|
| Orders, sourced sales | Count and sum of `amount_in_base` |
| Buyers, new buyers, new share | Distinct customers; those new per step 5 |
| Repeat buyers | New buyers who ordered again |
| Field overlap | Buyers who already belonged to a rep, as a share of buyers, and their sales |
| Discount given | Sum of `discount_in_base` |
| Partner cost | From `partner_costs`, over the window; a share of sales is applied to sourced sales |
| Net after discount and cost | Sourced sales minus partner cost (discount is already out of `amount_in_base`) |
| Cost per new buyer | (Discount given + partner cost) ÷ new buyers |
| Last order | Newest order date |
| Change | Against the last run's figures, when there is one |

## 7. Verdicts

| Verdict | When |
|---|---|
| **Grow** | New share at least half, overlap under the limit, and cost per new buyer below the company's average order |
| **Fix** | Overlap above the limit, or a code mostly used by existing customers: suggest a code limited to new customers or a smaller discount, and run Promo code leak check on it |
| **Watch** | Fewer than 5 orders in the window, or joined in the last 60 days |
| **End or rethink** | No order in the last 60 days, or partner cost above the sales they brought |

The company's average order comes from the same window's orders: total `amount_in_base` ÷ orders, or `fluid_api("/api/v202506/orders/stats?start_date=<window start>&end_date={{today}}", "GET")`.

## 8. Report

Lead with one short paragraph: how many partners, what they brought in together and as a share of the window's sales, how many buyers were new, and the one partner to act on first.

Then the table, best net first: partner, kind (member type or code), orders, sourced sales, new share, repeat buyers, field overlap, discount, partner cost, net, cost per new buyer, last order, verdict and the reason in a few words. Put partners with no sales in a short list underneath.

Close with what you sampled or couldn't read, and which costs the user didn't give.

## 9. Save the record

`write_file`:

- `partners/scorecard-{{today}}.json`: the window, partner types and codes, code owners, partner costs, overlap limit, and each partner's figures and verdict.
- `partners/scorecard-{{today}}.md`: the report from step 8.

Tell the user that running this again next quarter shows which partners grew, slowed or started overlapping with reps.
