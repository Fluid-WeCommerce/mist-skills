---
name: Unfinished enrollment forms
description: Find new reps who paid to join but never finished the enrollment form you require after checkout (tax ID, payout details, agreements), show who is stuck, why and for how long, and send reminders, fix the settings that block them and ask sponsors to help, only with your approval.
icon: file-warning
---

# Goal

Clear {{company.name}}'s backlog of unfinished enrollments as of {{today}}.

A company can require a form right after enrollment checkout: legal name, tax ID, payout details, agreement acceptance. Until a new rep finishes every such form, Fluid keeps their enrollment incomplete. They have paid for their kit, their sponsor is waiting on them, and the company usually can't pay them commissions or report what it paid them. In the US, a rep paid without a taxpayer ID means 24% backup withholding on reportable payments until a valid ID arrives. So the work here is to find everyone who still owes a form, see why the automatic reminders haven't worked, fix what blocks them, and remind the rest.

This skill reads first. It changes nothing (no reminder, no setting, no message) without the user's approval on a card.

# Rules

- **Read first, write only with approval.** Every write is one `fluid_api` call gated by `human_in_the_loop`. At most 3 cards per turn, then END your turn and wait for the clicks.
- **Never read or show sensitive answers.** Don't open respondents' answers, don't export with `include_sensitive`, and never put a tax ID, birth date or bank detail in the chat or a file. You need only who owes a form, not what they wrote.
- **Plain words.** Name people, forms and countries. No ids, paths, JSON or field names in the chat.
- **Don't promise tax or legal outcomes.** Say what is missing and what it usually blocks. Leave withholding and reporting decisions to the user's finance or tax adviser.
- If a write is refused, say in plain words that the user's role can't make that change and leave it. Never retry another way.

# Steps

## 1. Find the required enrollment forms

1. `fluid_api("/api/forms?with_form_type=post_purchase&with_status=active&per_page=100", "GET")`, then the next `page` until `pagination.total_pages` is reached. Keep each form's `id`, `title`, `countries` and response count.
2. For each form, `fluid_api("/api/forms/<id>/analytics", "GET")` for `form_statistics` (completed and incomplete counts, completion rate) and the questions it asks (`form_elements`, by `title` only). Note which forms ask for tax or payout details: a question marked `sensitive_info`, or one whose title names a tax ID, SIN, SSN, bank or payout.
3. If there are no active post-purchase forms, say in one line that {{company.name}} requires no form after enrollment, so nothing can be stuck here, and stop.

## 2. List who still owes each form

For each form:

1. `fluid_api("/api/forms/<id>/incomplete_enrollees?per_page=100&page=1", "GET")`, then the next `page` until `pagination.total_pages`. Keep `enrollment_id`, `name`, `email`, `last_reminder_sent_at`, `eligible` and `skip_reason`.
2. A **404** on the first form means manual enrollment reminders aren't turned on for this company. Go to step 3 instead and remember that reminders can't be sent from here: tell the user once, in a sentence, that Fluid support can turn manual enrollment reminders on.
3. A **422** means the form isn't post-purchase; skip it.

## 3. Without manual reminders: work out who owes a form

Only when step 2 returned 404.

1. `fluid_api("/api/v2/orders?type=enrollment_order&start_date=<MM/DD/YYYY, 90 days before {{today}}>&end_date=<MM/DD/YYYY, {{today}}>&per_page=100&page=1", "GET")`, then the next `page` until `meta.next_page` is empty. Keep the orders whose `financial_status` is paid, with `id`, `order_number`, `created_at`, `country_code` and `enrollment_pack_id`.
2. For each order, `fluid_api("/api/v202506/orders/<id>", "GET")` for the buyer's name and email.
3. For each form, `fluid_api("/api/forms/<id>/export_csv?with_completion_status=completed&columns[]=name&columns[]=email", "POST")` and read the CSV at the returned URL with `web_fetch`. Ask for those two columns only, never sensitive answers, and don't save the file.
4. An enrollment owes a form when its order's country is one of the form's countries and the buyer's email isn't among that form's completed responses. Say these are worked out from orders and responses, not read from Fluid's own list.

## 4. Add what matters about each person

For every person who owes a form (cap at 300, newest first, and say so if you cut it):

1. `fluid_api("/api/v2025-06/members/find?email=<email>", "GET")`, then `fluid_api("/api/v2025-06/members/<member_id>", "GET")` for `created_at` (the day they joined), `country_code`, member type, `activity_status` and `sponsor`.
2. **Days waiting:** {{today}} minus the day they joined.
3. **Money waiting on them:** their customers' orders since joining, from `fluid_api("/api/v2025-06/members/<member_id>/credited_orders?start_date=<join date>&end_date={{today}}&status=completed&per_page=100", "GET")`, then the next `page` while there are more: count and total in the order currency. Never add different currencies. This is the sales that may earn them commissions the company can't pay yet.
4. **Their sponsor:** name and whether the sponsor is active, from the members endpoint.

## 5. Sort them

Put each person in one group, in this order:

| Group | Who | What helps |
|---|---|---|
| **Blocked by a setting** | `skip_reason` is `email_disabled` | The company's enrollment-completion email is off, so no reminder can go to anyone. Turn it on (step 7). |
| **Can't finish online** | `not_resumable`, `no_resume_url` or `no_email` | A reminder can't help. Their sponsor or the support team has to reach them; list them for a call. |
| **Paused** | `cart_paused` | Someone paused the enrollment on purpose. Ask the user before doing anything. |
| **Earning but unpaid** | Anyone else with customer sales since joining | Remind now, and ask the sponsor to help. Top of the list. |
| **Stuck over 14 days** | Waiting 15 days or more, no sales | Remind and ask the sponsor to help. |
| **Recently joined** | Waiting 14 days or less | Automatic reminders are still working. Remind only if the last reminder was more than 3 days ago. |
| **Just reminded** | `recently_reminded` | A reminder went out in the last 24 hours. Leave them. |

## 6. Report

Open with one decision line, for example: "37 new reps paid to join but haven't finished your US tax and payout form. 9 of them already have customer sales ($2,140) they can't be paid for yet. Your enrollment-completion email is on, and 31 can be reminded now."

Then:

- A table per form: form title, countries, completion rate, how many owe it, and the count in each group.
- The **Earning but unpaid** people: name, country, days waiting, their customer sales, sponsor.
- The **Can't finish online** people with their sponsor, so someone can call them.
- One line per form that asks for tax or payout details: "Until these are done, these reps can't be paid in full and may not be reportable at year end. Check with your finance team how you handle payments to them."

Save the table to `reports/unfinished-enrollment-forms-{{today}}.md` with `write_file`, using names, countries and counts only. No emails.

## 7. Act, with approval

Offer the actions that apply, most useful first. Propose each with `human_in_the_loop` (source `"agent"`, a short title, a fresh `suggestion_id` of the form `"fluid-api:<random>"`, and what it will do in plain words as `description`). END YOUR TURN after the cards. After approval, call the same request with `approval_id`.

1. **Turn the enrollment-completion email back on** (only if some enrollees were `email_disabled`): `fluid_api("/api/v2025-06/company-email-settings", "GET")`, find the setting whose `email_type` is `enrollment_completion`, then `fluid_api("/api/v2025-06/company-email-settings/<id>", "PATCH", { "active": true })`. Read the list again to confirm.
2. **Send reminders**, one card per form: `fluid_api("/api/forms/<id>/send_reminders", "POST", { "enrollment_ids": [<the eligible people the user chose>] })`. Report `sent` and every `skipped` reason in plain words. Then read `incomplete_enrollees` again and confirm each reminded person's `last_reminder_sent_at` is today.
3. **Ask sponsors to help**, for the Earning but unpaid, Stuck over 14 days and Can't finish online groups: draft one short email per active sponsor naming their new reps who haven't finished, why it matters to them both, and to point them to the reminder email or the support team. Show the drafts first. For the ones the user approves, look up how to reach the sponsor with `fluid_api("/api/company/v2026-10/members/<sponsor member_id>/contact-methods", "GET")` and send with `fluid_api("/api/company/v2026-10/messages/email", "POST", { "member_id": "<sponsor member_id>", "message_type": "transactional", "subject": "<subject>", "text": "<body>", "idempotency_key": "unfinished-enrollment:<sponsor member_id>:{{today}}" })`. Never include the new rep's email, phone or anything they entered in a form. Name them only.

Finish with what was sent, fixed and left for a person, and suggest running this again in a week.
