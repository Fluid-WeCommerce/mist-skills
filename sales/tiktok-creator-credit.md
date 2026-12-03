---
name: TikTok creator credit
description: Find TikTok Shop sales from creators Fluid couldn't match to a rep, work out which rep each creator is, and match only the ones you approve, so their open orders and every later sale credit the right person before the orders ship.
icon: badge-check
---

# Goal

Make sure {{company.name}}'s reps get credit for what they sell on TikTok Shop, as of {{today}}. When a rep sells through their TikTok affiliate account, Fluid credits the order to the member whose TikTok account matches the creator. When it finds no match, or more than one, the order lands on the house account (if one is set) or on nobody. This skill finds those creators, identifies the rep behind each one, and matches the ones the user approves.

Why it matters, and why now. A match credits every later order from that creator to the rep, and moves the creator's **open** orders (not yet shipped, cancelled or refunded) that sit on the house account or credit no one. Orders that have already shipped never move. Every day a rep's creator account stays unmatched, more of their sales ship with no credit, and that rep sees TikTok as a channel that competes with them.

# Rules

- **Read first, change only with approval.** Every match is a `fluid_api` POST, and every batch of matches goes on one `human_in_the_loop` card first. The house account is a separate card.
- **Never guess a person.** Propose a match only when the evidence names exactly one active member (step 4). Everything else goes to the user as "needs a human", with the candidates you found.
- **A match does three things. Say all three on the card:** later orders from the creator credit the member; open orders on the house account or with no credit move to the member; and the buyers of moved orders are placed under that member. Orders credited to any other rep are never changed, and shipped orders never move.
- **Never message a rep or creator from this skill.** The step 7 note is text the user can send.
- **Plain words in chat.** Name creators by handle and reps by name. No ids, paths or JSON.
- Reading TikTok orders and matches needs orders view access, members view to look reps up, and company-settings view to read the accounts. Creating a match needs orders update; setting a house account needs company-settings update. If a write is refused because the user's role can't make it, say so in plain words and stop that step. Never retry another way.

# Steps

## 1. Find the TikTok Shop accounts

1. `fluid_api("/api/v202506/sales-channel-connections?filter[provider]=tiktok", "GET")`. Keep accounts whose `status` is `connected`. If there are none, say "No TikTok Shop is connected" in one line and stop. If an account is `expired` or `deauthorized`, say so first: orders stop coming in until the owner reconnects it in Fluid's settings.
2. For each connected account, `fluid_api("/api/v202506/tiktok/connection?connection_id=<id>", "GET")`. Note the shop name, region and `house_member_id`. When it is set, read that member with `fluid_api("/api/v2025-06/members/<house_member_id>", "GET")` for the name.
3. Pass `connection_id` on every TikTok call below when the company has more than one account, and report each account on its own.

## 2. Collect the unmatched creators

1. `fluid_api("/api/v202506/tiktok/orders?connection_id=<id>&filter[attribution_state]=unmatched_creator&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]` until there are no more pages. Do the same with `filter[attribution_state]=ambiguous_creator`.
2. Group the rows by creator: by `creator_user_id` when it is present, otherwise by `creator_handle` lower-cased without a leading `@`. Rows with no handle at all are "no creator" orders. Count them, but they can't be matched.
3. For each creator keep: the handle, `creator_user_id`, the number of orders, the commission TikTok reported (`commission_cents`, `commission_currency_code`), and `last_error` (its `type` and `details`).
4. For each row with a `commerce_order_id`, `fluid_api("/api/v202506/orders/<commerce_order_id>", "GET")` for the amount, currency, sale date, status and `rep` (who it credits now). Mark an order **open** when it hasn't shipped and isn't cancelled or refunded. Above 200 orders, read the 50 newest per creator and say the totals are estimated from them. Rows with no `commerce_order_id` haven't come into Fluid yet: count them apart.
5. `fluid_api("/api/v202506/tiktok/creator-mappings?connection_id=<id>&page[limit]=100", "GET")`, paged the same way, for matches that already exist. A creator who is already matched but still shows up unmatched points at a member who is no longer active: list them under "matched to someone who left".

## 3. Read why each creator didn't match

Use `last_error.type` from step 2:

- `not_found`: no active member has this TikTok account on their profile. The usual case.
- `ambiguous`: more than one active member has it. `details.member_ids` lists them.
- `creator_conflict`: the handle belongs to a member already tied to a **different** TikTok account. The handle may have changed hands. Never propose a match for these: they are "needs a human".
- `blank_handle`: TikTok sent no creator. Not matchable.

## 4. Find the rep behind each creator

For `not_found` and `ambiguous` creators, largest open sales first:

1. **Candidates.** For `ambiguous`, read each member in `details.member_ids` with `fluid_api("/api/v2025-06/members/<id>", "GET")`. For `not_found`, `fluid_api("/api/v2025-06/members/find?username=<handle>", "GET")`, then `fluid_api("/api/v2025-06/members?filter[search]=<handle>&filter[active]=true&page[limit]=25", "GET")`. Keep each candidate's name, member type, `active`, `username`, `tiktok`, country and sponsor.
2. **Grade the evidence.**
   - **Sure:** exactly one active member whose `username` equals the handle (ignoring case and `@`), or, for an `ambiguous` creator, exactly one of the candidates is an active rep and the others are customers or inactive. Propose it.
   - **Needs a human:** a name that only looks like the handle, several reps, a candidate in a different country from the creator's shop, a candidate who isn't a rep, or a `creator_conflict`. Show the candidates and ask the user who it is. When the user names the member, treat it as sure.
   - **No candidate:** say so and keep the creator for the step 7 note.
3. Check `fluid_api("/api/v2025-06/member-types", "GET")` once to know which member type slugs are reps.

## 5. Report

Lead with one line per TikTok account: creator orders that credit no rep over the window the orders cover, their sales, how much of that is still open, and whether a house account is set.

Then one table, largest open sales first: creator handle, orders, sales, open orders and their value, the proposed rep and why ("username matches", "only rep of the three"), and the grade. Put "needs a human" and `creator_conflict` creators first, then "matched to someone who left", then "no candidate". End with the "no creator" and "not yet in Fluid" counts.

## 6. Match what the user approves

1. Put every **sure** match (and every one the user named) on **one** `human_in_the_loop` card, at most 25 creators per card:
   - `source` `"agent"`
   - `suggestion_id` `"tiktok-creator-credit:<connection id>:<sorted creator handles hash>"`
   - title `Credit <N> TikTok creators to their reps`
   - in `description`, each creator's handle, the rep's name, the open orders that would move and their value, and the three effects from the Rules
   - in `proposed_action`, the exact list of handle → member

   END YOUR TURN.
2. After Approve, for each creator: `fluid_api("/api/v202506/tiktok/creator-mappings", "POST", { "connection_id": <id>, "creator_handle": "<handle>", "creator_user_id": "<creator_user_id or null>", "member_id": "<member uuid>" })`. If the user has "Ask before making changes" turned on, Mist refuses the write and names a card title: propose that card, end your turn, and retry the same call with `approval_id` after the click. Matching the same creator again replaces the earlier match.
3. Read each response back: the mapping's `creator_handle` and `member_id` are what you sent. A 422 means the request was invalid or the member isn't active: report it for that creator and carry on.
4. Open orders move in the background. A minute later, re-read the creator's orders with `fluid_api("/api/v202506/tiktok/orders?connection_id=<id>&filter[commerce_order_id]=<id>", "GET")` for two or three of them and confirm `attribution_state` is `attributed`. Say that the rest follow on their own.
5. Record the outcome with `human_in_the_loop` in mode `record_outcome`, same `suggestion_id`. Append a line per creator to `tiktok-creator-credit-log.md` with `write_file`: the date, account, handle and rep's name, so the next run shows what changed.

## 7. House account and wrap-up

1. If an account has **no house account** and step 2 found orders that credit no one, explain it in one line: a house account takes credit for TikTok orders with no creator or an unmatched one, **from the moment it is set**; it never changes earlier orders. Ask whether the company wants one and which member it is. Only if the user names one, propose it on its own card (title `Set <member> as the TikTok house account for <shop>`, `suggestion_id` `"tiktok-house-account:<connection id>:<member id>"`), END YOUR TURN, then `fluid_api("/api/v202506/tiktok/connection?connection_id=<id>", "PATCH", { "house_member_id": "<member uuid>" })` and read `house_member_id` back.
2. Finish with what was matched, the open sales that now credit a rep, what is left for a human and why, and a short note the user can send to the field: reps who sell on TikTok Shop should tell the company their exact TikTok handle so their sales credit them. No income or product claims. This skill sends nothing itself.
