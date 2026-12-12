---
name: Staff order overrides
description: List every order your own staff changed by hand in a period (created in the admin, marked paid with cash, marked free, edited after checkout, refunded or moved to another rep), group it by who did it, and flag the patterns an auditor would ask about, such as month-end bunching, the same reps benefiting, or staff changing orders on their own team.
icon: user-search
---

# Goal

Review the hand-made order actions at {{company.name}} for one period and answer one question: **did our people change orders the way we intend, and is there anything I should look at privately?**

In a direct-sales company a few admins can create an order, mark it paid with cash, mark it free, edit it after checkout, refund it or move its credit to a different rep. Each of those moves money or commission without a payment provider or a customer in the loop. Almost all of them are honest: a phone order, an event sale, a goodwill refund. Retail loss-prevention teams catch the rare bad one by reviewing these exceptions by person on a regular schedule, not one at a time. This skill does that review for Fluid orders.

At the end the user has:

1. A one-paragraph answer: how many hand-made actions, how much money they touched, and the one thing to look at first.
2. A table by staff member: what each person did, how often and for how much.
3. Patterns worth a private look, each with the facts behind it.
4. A dated record in the project, so next period's run can compare.

# Rules

- **Read only.** This skill changes nothing: no order, refund, code, member or role. Fixes are the user's call, made in Fluid by the right person.
- **Facts, never accusations.** Say what the records show ("11 of the 14 cash payments were marked by Casey on the last two days of the month"), never why. Most patterns turn out to be an unwritten process. Say so when that is the likely reading.
- **Keep it private.** The report names staff. Show it to the user only. Don't post it in a shared channel or message anyone it names. Save the record only inside the project, and tell the user the file names staff.
- **The same test for everyone,** including senior staff and the user's own team.
- **Talk in plain words.** Name people, customers, reps, orders by their order number, amounts and dates. Don't show ids, paths, JSON or tool names in the chat.
- **Say what you didn't check.** If a read is refused or you sampled, say in plain words which part and carry on with the rest.

# Steps

## 1. Load the last run and confirm the period

1. `list_dir` on `staff-overrides/` in the active project. If there is an earlier record, read the newest `review-<period>.json` with `read_file`: per-person counts and amounts, people the user cleared with a reason ("Casey takes phone orders"), and the user's thresholds.
2. Ask the user once, in one `steps` panel, prefilled from the last run when there is one:
   - **Period:** last calendar month (default), or a commission period with start and end dates, plus the company's time zone.
   - **Large refund:** amount at or above which a refund gets a second look. Default $500.
   - **Quick refund:** days after the sale within which a refund gets a second look. Default 2.
   - **Month-end window:** last days of the period that count as month-end. Default 3.
   - **Who may take cash or phone payments:** names, or "nobody".

## 2. Know who the staff are

1. Page through `fluid_api("/api/v2/admins?active=true&per_page=100&page=<n>", "GET")` until a page comes back short, then once more with `active=false` for admins removed recently. Keep `computed_full_name`, `computed_email`, `roles` and `created_at`.
2. For each admin, `fluid_api("/api/v2025-06/members/find?email=<computed_email>", "GET")`. A hit means the person also has a member account. Keep its `name`, `member_type_slug` and `legacy_user_company_id`. Treat it as a **possible match** and say so.
3. Collect each of those members' team as needed in step 5 with `fluid_api("/api/v2025-06/members?filter[sponsor_member_id]=<member id>&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]`.

## 3. Find the orders staff touched

Build one candidate list, de-duplicated by order:

1. **Orders sold in the period:** page through `fluid_api("/api/v202604/orders?filter[start_date]=<start>&filter[end_date]=<end>&filter[timezone]=<tz>&page[limit]=100", "GET")`, passing `meta.pagination.next_cursor` back as `page[cursor]` until it is null. Keep an order when any of these is true:
   - `source` is `admin`: staff created it.
   - `amount` is 0 with at least one item: possibly marked free.
   - `financial_status` mentions a refund.
   - `updated_at` is more than a day after `sale_date`: possibly edited later.
2. **Cash marked as paid:** page through `fluid_api("/api/v202506/transactions?payment_action=record&type=live&sorted_by=created_at_desc&page[limit]=100", "GET")` with `page[cursor]`, and stop once `created_at` is before the period. Find each payment's order with `fluid_api("/api/v202604/orders?filter[cart_token]=<cart_token>", "GET")`.
3. **Refunds issued in the period, including on older orders:** the same walk with `payment_action=refund`. Keep `amount`, `created_at`, `customer_name` and the order.
4. Tell the user the candidate count. Above 600 orders, read the newest 600 in the next step, say the results are a sample, and offer to run the rest.

Edits made in the period to orders sold before it are only found when the older order was refunded or paid in cash in the period. Say so in the report.

## 4. Read who did what

For each candidate order:

1. `fluid_api("/api/v202506/order_change_logs?order_id=<id>&per_page=100", "GET")`. Keep entries dated in the period whose `metadata.note_type` is one of the following, with `user_company.full_name` as who did it:
   - `order_marked_paid` or `marked_paid`: marked paid
   - `order_marked_free` or `free`: marked free
   - `order_refunded` or `refund_accepted`: refund
   - `sponsor_updated`: credit moved to another rep
   - `order_reopened`, `order_cancelled` or `order_approved`: status changed by hand
2. `fluid_api("/api/v202604/orders/<order_id>/edits", "GET")`. Keep edits dated in the period with `editor_type` `admin` or `operator`, with `total_before`, `total_after` and each operation's `edit_type` (`discount_applied`, `adjustment_added`, `item_added`, `item_removed`, `item_modified` and the rest). Match the editor to a person through the change log entry of the same time when there is one. Otherwise say "an admin".
3. `fluid_api("/api/v202506/orders/<id>", "GET")` for the order's `rep` (who holds the credit), `customer`, `sale_date`, `amount`, `total_cv`, `total_qv`, `discount_codes` and `refunds`.

## 5. Look for patterns

Group the actions by person, then mark each sign that applies:

| Sign | When it applies | Why it matters |
|---|---|---|
| **Cash with no one allowed** | Marked paid by someone not on the user's cash list, or any cash when the list is "nobody" | Money recorded as received that no provider saw |
| **Month-end bunching** | At least half of a person's marked-paid, free, edit or credit actions fall in the month-end window, and at least 5 of them | Hand-made volume just before a rank or bonus cut-off |
| **Same reps benefit** | At least 60% of a person's actions (and at least 5) land on orders credited to the same one or two reps | Favors, or a rep leaning on a friendly admin |
| **Own team** | The person is a possible match to a member, and the order's credited rep, customer or the new sponsor is that member or someone they sponsored | Staff changing their own or their team's volume |
| **Edit raised volume or cut the price** | An edit whose `total_after` is lower than `total_before` with no refund, or whose operations added a discount or adjustment, after the period's month-end window began | Price or volume changed after the sale, near a cut-off |
| **Large or quick refund** | A refund at or above the large-refund amount, or within the quick-refund days of the sale | The most common refund abuse in retail exception reports |
| **Create and refund** | The same person created or edited an order and also refunded it | One person both doing and undoing, with no second pair of eyes |
| **Credit moved** | Any `sponsor_updated` entry | Commission moved by hand. The user should be able to name the request behind it |
| **New pattern** | A person's count of an action is at least 3 times their last run, and at least 5 | A change worth one question |

Leave out people the user cleared last time for the same reason, and list them as "cleared before".

## 6. Report

Lead with the answer. One short paragraph: the period, how many hand-made actions and how much money they touched, how many people made them, and the one thing to look at first, or "nothing that needs a closer look".

Then a table by person, most actions first: name, possible member match (yes or no), orders created, marked paid (count and amount), marked free (count and value), edits (count and net change), refunds (count and amount), credit moves, and the signs that applied in plain words.

Then **worth a private look**: each sign with the facts behind it (orders by order number, dates, amounts, the reps credited) and a suggested next step:

| Sign | Suggested next step |
|---|---|
| Cash with no one allowed | Ask finance to match each one to a deposit or receipt |
| Month-end bunching or same reps benefit | Ask the person's manager what the orders were, before anyone else hears about it |
| Own team | Decide whether staff may sell and change their own team's orders. If not, ask whoever manages admin access to separate the roles |
| Create and refund | Have a second person approve refunds on orders the same person created or edited |
| Credit moved | Match each move to a written request; ask for the ones with none |
| Large or quick refund | Check the reason with customer care |

Close with what you did not check: sampled orders, edits to older orders, and reads that were refused.

## 7. Save the record

`write_file`:

- `staff-overrides/review-<period>.json`: the thresholds, the cash list, per-person counts and amounts by action, and the people the user cleared with their reason. Ask the user before you save each clearing.
- `staff-overrides/review-<period>.md`: the paragraph, the tables and the private-look list from step 6, the candidate count and whether it was sampled, and what was not checked.

Tell the user the files name staff and should stay private. Running this again next period shows what changed.
