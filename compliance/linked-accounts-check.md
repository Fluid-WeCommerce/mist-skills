---
name: Linked accounts check
description: Find recent enrollments that share a card, phone, email or address with other accounts on the same team, group them into possible matches with the kits, volume and sponsor behind each, and hand a dated, read-only review to whoever decides.
icon: users-round
---

# Goal

Check {{company.name}}'s enrollments from the last 60 days (to {{today}}) for accounts that look like the same person or household. In direct sales this is how kits get stacked, fast-start and new-customer bonuses get farmed, and ranks get bought: one person opens several accounts with their own card under the same sponsor. A shared card, phone, email or address is a **possible match**, never proof. Spouses, roommates and a parent buying for a child share them honestly.

The result is a short, dated review: each group of linked accounts, what links them, who sponsored them, what they bought and what it did for the upline. A person decides what happens next.

# Rules

- **Read-only.** This skill changes nothing: no member, order, sponsor or account. Its only write is the review file in step 7.
- **Facts, not accusations.** Write "these three accounts used the same card", never "fake accounts" or "fraud".
- **Protect details.** In the chat and the review, show cards as brand and last four only, addresses as street name and town only, and emails or phones only as "same email" / "same phone". Don't show ids, paths or JSON.
- **Same tests for everyone.** Apply the same match rules to a new rep and a top leader. Never skip a group because of who benefits.
- If a read is refused, say in plain words which check couldn't run (for example "saved cards") and carry on with the others.

# Steps

## 1. Settle the window and the household rule

1. Look for `linked-accounts-policy.md` in the active project with `read_file`. If it exists, use it and show a one-line summary.
2. If not, ask once, with defaults the user can accept:
   - **Window:** enrollments in the last **60 days**.
   - **Household rule:** two accounts at one address are fine if they have different names and different cards (most policies allow a spouse). The user can say "one account per household" instead.
   - **Who decides:** the person or bot the review goes to (Field Compliance Officer, if the company runs one).
3. Save the answers to `linked-accounts-policy.md` with `write_file`.

## 2. List the enrollments

1. `fluid_api("/api/v202604/orders?filter[type]=enrollment_order&filter[start_date]=<window start>&filter[end_date]={{today}}&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]` until it is null. Keep each order's `id`, `member_id`, `sale_date`, `amount_in_base`, `total_cv`, `first_name`, `last_name` and `email`.
2. If there are none, say so in one line and stop. If there are more than 500, tell the user and offer a shorter window before going on.

## 3. Gather each account's details

For every enrolled member:

1. `fluid_api("/api/v2025-06/members/<member_id>", "GET")`: name, `email`, `phone`, `member_type_slug`, `sponsor`, `country_code`, `created_at`, `active`, `orders_count`.
2. `fluid_api("/api/v202506/orders/<enrollment order id>", "GET")`: `shipping_address`, `billing_address`, `phone`, `items` (the kit), `total_cv`, `discount_codes`, and any refunds.
3. `fluid_api("/api/v2025-06/members/<member_id>/payment_methods", "GET")`: each card's `card_brand`, `last_four`, `exp_month` and `exp_year`.

## 4. Add the team around them

Stacking happens under one sponsor, so compare each new account with its neighbours, not just with the other new accounts:

1. For each distinct sponsor, get the sponsor's own details as in step 3 (for the address, use their latest order from `fluid_api("/api/v202506/members/<sponsor member_id>/orders?page[limit]=1&sort=-created_at", "GET")`).
2. List the sponsor's other personal enrollees from the last 12 months: `fluid_api("/api/v2025-06/members?filter[sponsor_member_id]=<sponsor member_id>&filter[created_at_from]=<12 months ago>&page[limit]=100", "GET")`, following the cursor. Get their details as in step 3.
3. For each new account's phone, check the whole company once: `fluid_api("/api/v202604/orders?search=<phone digits>&page[limit]=25", "GET")`. Add any other buyer it finds, with that order's details.

## 5. Match and group

1. Normalize before comparing:
   - **Card:** brand + last four + expiry month and year.
   - **Email:** lowercase, drop anything after `+` in the name part, and for Gmail drop dots in the name part.
   - **Phone:** digits only, last 10.
   - **Address:** lowercase street line without punctuation or unit words (apt, unit, suite, #), plus the first 5 characters of the postal code and the country.
2. Link two accounts when they share a card, email, phone or address. Group linked accounts together (if A links to B and B to C, all three are one group). Ignore links between an account and itself.
3. Grade each group:
   - **Strong:** a shared card, or a shared email.
   - **Medium:** a shared phone, or a shared address with different surnames.
   - **Household:** a shared address and surname, different cards. Keep it only if the household rule says one account per household, or if the group has three or more accounts.
4. Drop groups of one.

## 6. Show what each group did

For each group, strongest first:

1. **Who benefits.** The sponsor of each account. When they differ, find the nearest common upline with `fluid_api("/api/company/v2026-10/genealogy/members/<member_id>/nodes", "GET")` and then `fluid_api("/api/company/v2026-10/genealogy/nodes/<node id>/ancestors", "GET")` for each account.
2. **What it bought.** Kits and total CV across the group's enrollment orders, and how many accounts have ordered again since enrolling. An account with one order and nothing since is worth noting.
3. **What changed upline.** Rank changes for the sponsor or common upline in the window: `fluid_api("/api/v202506/user_company_change_logs?user_company_id=<legacy_user_company_id>", "GET")`. Note a rank change within 30 days of the group's enrollments.
4. **Refunds.** Any enrollment order in the group that was refunded after the period it counted in.

## 7. Report

1. Lead with one line: how many enrollments were checked, how many groups were found and how many are Strong.
2. Then one short block per group, strongest first, for example:
   > **Strong: 3 accounts, same card (Visa ending 4242), same street in Provo.** Enrolled Oct 28 to Oct 31 under Jamie Cole, each with the Starter Kit (450 CV in total). None has ordered since. Jamie moved up to Silver on Nov 1.
3. End with the counts by grade and the window used, and offer to hand the review to the person or bot named in step 1.
4. Save the review to `reviews/linked-accounts-{{today}}.md` with `write_file`, using the same masking rules, so later runs and auditors can see what was found and when.

If nothing matched, say so in one line, save the review anyway (a clean result is a record too), and stop.
