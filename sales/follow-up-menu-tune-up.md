---
name: Follow-up menu tune-up
description: Review which daily follow-up suggestions Fluid gives your reps against your own carts, orders, shares and lead forms, flag drafted messages that make earnings claims, and switch kinds on or off and reword them only after you approve.
icon: list-checks
---

# Goal

Every day Fluid gives each of {{company.name}}'s reps a short list of follow-ups in their app: a shopper who left a full cart, a customer's first order, a link the rep sent that was opened, a customer who keeps reordering without autoship, an unanswered chat, and about thirty other kinds. Most come with a message ready to send. The company decides which kinds are switched on and the one line reps read for each. Most companies never revisit that menu after launch, so reps get reminders that don't fit how the company sells, miss the ones that would, and some are handed a drafted message that talks about earning money.

As of {{today}}, this skill:

1. reads the company's follow-up menu
2. sizes what each kind would act on from the company's own data
3. checks the drafted wording reps are handed
4. recommends a short menu with a reason for every change, and reworded lines
5. applies only what the user approves, then reads it back and saves a baseline to compare against in 30 days

Steps 1 to 4 only read. Nothing changes until the user approves a card in step 5.

# Rules

- **Read first, change only with approval.** Every switch and every rewording goes on a `human_in_the_loop` card first, and you END YOUR TURN until the user clicks Approve. At most 3 cards per turn.
- **Switching a kind off stops new suggestions only.** Ones reps already have stay on their lists. Say so on the card.
- **One line for every rep.** A kind's line is the same for all reps in all countries. Keep it under 100 characters, plain, in the company's main field language, and free of any income, lifestyle or health claim.
- **This skill never messages reps or their contacts.** The closing note is text the user can send.
- **Plain words in chat.** Say "shoppers who left full carts", not `cart_abandoned`. No ids, paths or JSON in chat. Use the table in step 1 to translate.
- Call out every figure's window. Label estimates as estimates.
- If a read is refused, say in plain words which part you couldn't check and carry on. If a write is refused because the user turned on *Ask before making changes*, propose the exact title it returns with `human_in_the_loop`, END YOUR TURN, then retry the same call with `approval_id`. If the user's role can't make the change, say so and stop that step. Never retry another way.

# Steps

## 1. Read the menu

`fluid_api("/api/catch_up_settings", "GET")`. Each row has an `id`, a `name`, the `description` reps read and `active`. Rows the company never had are missing; that's fine.

Group them with this table, which also gives the plain words to use in chat:

| Group | Kinds (`name`) | In plain words |
| --- | --- | --- |
| **Close a sale** | `cart_abandoned`, `smart_link_shared_but_no_order`, `smart_link_clicked`, `page_view`, `recent_web_activity`, `shared_video_watched` | A shopper left a full cart; a link sent two days ago led to no order; someone opened a shared link, page or video |
| **Keep a customer** | `new_purchase`, `last_order_seven_days_ago`, `affiliate_order_ten_days_ago`, `multiple_orders_no_subscription`, `subscriptions_but_no_enrollment`, `left_a_review`, `new_product` | A first purchase; an order a week or ten days ago; reorders without autoship; on autoship but never joined as a member; a review worth thanking; a new product a contact hasn't seen |
| **Answer a person** | `unresolved_web_chat`, `unresolved_popup_lead`, `unresolved_media_comment`, `new_reaction`, `unread_message` | An unanswered chat, pop-up sign-up or comment; a reaction to something shared; unread messages |
| **Join** | `enrolled`, `new_purchased_lead` | A contact joined as a member; a purchased lead arrived |
| **Company news** | `upcoming_event`, `new_media_added`, `new_trending_media`, `new_training_material`, `new_leader_on_leaderboard` | An event in two days; new or trending media; new training; a new leader on the leaderboard |
| **Tidy a list** | `no_group_assigned`, `group_update_threshold_reached`, `task_overdue` | A contact in no group; a group untouched for 60 days; an overdue task |

## 2. Size each group from the company's data

Read only what you need, in this order. Stop a read at the window given.

1. **Carts.** `fluid_api("/api/v202604/analytics/dashboard/live_money_in_motion", "GET")`: the abandoned carts still in the recovery window and their value.
2. **Reorders and autoship.** Page `fluid_api("/api/v202506/orders?start_date=<90 days ago>&end_date={{today}}", "GET")` by cursor, at most 20 pages. Use each order's `customer`: count distinct customers with `orders_count` of 2 or more and `active_subscriptions_count` of 0 (reorders without autoship), and distinct customers with `active_subscriptions_count` above 0 (on autoship). Count first-time buyers (`orders_count` of 1). If you stopped at 20 pages, say the counts cover that many orders.
3. **Shares.** `fluid_api("/api/v202604/analytics/dashboard/field_leaderboard", "GET")`: this month's top reps by visitors and orders from their shares. Many visitors with few orders means links are opened and not followed up.
4. **Chat and pop-ups.** `fluid_api("/api/v2025-06/widgets/chats", "GET")` and `fluid_api("/api/v2025-06/widgets/popups", "GET")`. If none is live, the "answer a person" kinds for chats and pop-ups have nothing to act on.
5. **Contacts.** Find the rep member types with `fluid_api("/api/v2025-06/member-types", "GET")`, then take 10 active reps with `fluid_api("/api/v2025-06/members?filter[active]=true&filter[member_type_slug][]=<slug>&page[limit]=10", "GET")`. For each, `fluid_api("/api/company/contacts?member_id=<member_id>&per_page=1", "GET")` and read `meta.total_count`. Reps with no contacts get no contact follow-ups at all; say how many of the 10 have none.
6. **Purchased leads.** `fluid_api("/api/leads/detail", "GET")`. If the company doesn't buy leads, `new_purchased_lead` has nothing to act on.

## 3. Check the words reps are handed

1. **The new-member welcome.** The drafted message for `enrolled` tells the new member about wholesale pricing, "potential to earn weekly commissions" and "unlimited business volume from downline members". Reps can edit it before sending, but many send it as written. If `enrolled` is on, or you are about to recommend it, flag this to the user plainly: it is an earnings statement in a rep's voice, and regulators and the DSA code treat those as income claims. Recommend the company's compliance lead decide before it stays on.
2. **A sample of real drafts.** `fluid_api("/api/catch_ups", "GET")` returns the user's own follow-ups with their drafted messages, when the user also sells. Read up to 10. Flag any draft that promises results, health outcomes or money, and any that reads pushy.
3. **The lines reps read.** For each active kind, check its `description`: vague ("Notify when an affiliate's order was placed 7 days ago."), jargon ("affiliate", "SmartLink"), or not in the field's language. Draft a replacement for each: what happened and what to do, in under 100 characters. For example, "Notify when a contact abandons their cart with items left inside." could become "A customer left items in their cart. A friendly check-in today often saves the sale."

## 4. Recommend a menu

Lead with one sentence: how many kinds are on, how many you'd change, and the one change with the biggest number behind it. For example: *"340 customers reordered in the last 90 days without autoship, and the reminder for that is off."*

Then one table, biggest number first: kind (plain words), on or off now, your recommendation (keep, switch on, switch off, reword), the number behind it with its window, and a one-line reason.

How to decide:

- **Switch on** a "close a sale" or "keep a customer" kind when step 2 shows it would act on a real number of people.
- **Switch off** kinds with nothing to act on (no chat box, no purchased leads), and "company news" or "tidy a list" kinds when the menu already has more than about ten kinds on. Fewer, better reminders get acted on.
- **Hold** `enrolled` until compliance decides (step 3).
- **Reword** every active kind whose line you flagged.

Ask the user which rows to apply. Don't apply a row they didn't pick.

## 5. Apply what the user approves

1. Put the switches the user picked on **one** `human_in_the_loop` card:
   - `source` `"agent"`
   - `suggestion_id` `"follow-up-menu:<{{today}}>:switches"`
   - title `Change <N> rep follow-up reminders`
   - in `description`, each kind in plain words with on → off or off → on and its reason, and that switching off doesn't remove reminders reps already have
   - in `proposed_action`, the exact list of `name` → `active`

   END YOUR TURN.
2. After Approve, for each: `fluid_api("/api/catch_up_settings", "POST", { "catch_up_setting": { "name": "<name>", "active": <true|false> } })`. It works whether or not the company had the row. A 422 means the name or value was refused: report that kind and carry on.
3. Put the rewordings on a second card (title `Reword <N> rep follow-up reminders`, `suggestion_id` `"follow-up-menu:<{{today}}>:wording"`), each with the old and new line. END YOUR TURN.
4. After Approve, for each: `fluid_api("/api/catch_up_settings/<id>", "PATCH", { "catch_up_setting": { "description": "<new line>" } })`.
5. Read the menu back with `fluid_api("/api/catch_up_settings", "GET")` and confirm every change. Record the outcome with `human_in_the_loop` in mode `record_outcome`, same `suggestion_ids`.

## 6. Save a baseline and wrap up

1. Append to `follow-up-menu-log.md` with `write_file`: the date, each change, and the numbers from step 2 (abandoned carts and value, reorders without autoship, on autoship, first-time buyers, leaderboard visitors and orders, reps with no contacts out of 10). The next run compares against these. Save no names, emails or phone numbers.
2. Finish with what changed, what was held and why, and a short note the user can send to the field: which reminders are new, what to do when one appears, and that a same-day reply works best. No income or product claims.
3. Suggest running this again in 30 days to see whether carts recovered, reorders moved to autoship, and shared links led to more orders. Say any change "followed" the menu change, never that it caused it.
