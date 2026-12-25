---
name: Agreement re-acceptance
description: After you change a rep agreement or your policies and procedures, find every active rep who hasn't accepted the new text, rank them by what's at stake, and send reminders, a company announcement and sponsor nudges only with your approval.
icon: file-check
---

# Goal

Find out, as of {{today}}, which of {{company.name}}'s active reps have accepted the current version of each agreement that applies to them, and get the rest to accept it.

Direct-sales companies change their distributor agreement, policies and procedures and compensation plan terms all the time, and the change only protects the company if reps actually agreed to it. Courts have refused to enforce amended online terms when the company could show only an email or continued use, not a click (Sifuentes v. Dropbox, 2022), and have thrown out arbitration clauses a direct seller could change at will (Morrison v. Amway, 5th Cir. 2008). So after a change, the company needs a list of who has accepted the new text, who hasn't, and a record of every reminder it sent.

This skill reads first. It sends nothing and changes nothing without the user's approval on a card.

# Rules

- **Read first, write only with approval.** Every send is one `fluid_api` call gated by `human_in_the_loop`. At most 3 cards per turn, then END your turn and wait for the clicks.
- **Fluid can't accept for a rep.** Reps accept in their own account (Fluid asks at sign-in and checkout). Never record an acceptance on a rep's behalf, and never offer to.
- **Not legal advice.** Say who has and hasn't accepted, and when. Whether an unaccepted change binds anyone is for the company's counsel.
- **Plain words.** Name reps, agreements, countries and dates. No ids, paths, JSON or field names in the chat, and no emails in files.
- If a call is refused, say in plain words that the user's role can't make that change and leave it. Never retry another way.

# Steps

## 1. Pick the agreements

1. `fluid_api("/api/agreements?status=active&per_page=100&page=1", "GET")`, then the next `page` until `meta.next_page` is empty. Keep each agreement's `id`, `title`, `kind`, `required_on_checkout`, `company_country_ids` (empty means it applies in every country) and `updated_at`.
2. `fluid_api("/api/settings/company_countries", "GET")` to turn `company_country_ids` into country names and ISO codes.
3. Show the list with each agreement's countries and last-changed date, and ask with `steps` (or a short question) which agreements reps must accept, and **the date the new text took effect** for each. Offer the agreement's last-changed date as the default, and say it moves for any edit, even a typo fix, so the user's date is better. Skip customer-only agreements (refund, shipping, subscription terms) unless the user picks them.

## 2. List the reps each agreement applies to

1. `fluid_api("/api/v2025-06/member-types", "GET")` and keep the slugs of rep types (not customers). Ask if it's unclear which types are reps.
2. For each chosen agreement and each of its countries (or once with no country filter when it applies everywhere): `fluid_api("/api/v2025-06/members?filter[active]=true&filter[member_type_slug][]=<slug>&filter[country_iso]=<ISO>&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]` until it is empty. Keep `id`, `name`, `country_code`, `created_at` and `orders_count`.
3. Reps who joined on or after the effective date accepted the current text when they enrolled, if the agreement was on their enrollment. Keep them in the list; step 3 confirms it.

## 3. Read who accepted, and when

For each chosen agreement:

1. `fluid_api("/api/agreements/<id>/acceptances?per_page=100&page=1&sorted_by=accepted_at_desc", "GET")`, then the next `page` until `meta.next_page` is empty. Keep `member_id`, `accepted_at`, `acceptance_context` and `acceptance_method`.
2. For each rep, take their latest acceptance of that agreement and put them in one group:

| Group | Meaning |
|---|---|
| **Accepted the current text** | Latest acceptance on or after the effective date |
| **Accepted an older text** | Latest acceptance before the effective date |
| **Never accepted** | No acceptance on record at all, often reps imported from an old system or added before the agreement existed |

3. Note any acceptance whose `acceptance_method` is `agent_confirmed` (a staff member or agent confirmed it for the rep). Count them separately; counsel may want to know.

## 4. Rank who matters most

For every rep still owing an acceptance (cap at 500, highest stakes first, and say so if you cut it):

1. **Leaders first:** `fluid_api("/api/v202506/ranks", "GET")` for the rank ladder; for reps in the top ranks or with the most orders (`orders_count`), `fluid_api("/api/v2025-06/members/<id>", "GET")` for rank and sponsor. Leaders' teams follow them, and disputes with leaders cost the most.
2. **Selling now:** reps with customer orders credited to them in the last 90 days, from `fluid_api("/api/v2025-06/members/<id>/credited_orders?start_date=<90 days before {{today}}>&end_date={{today}}&status=completed&per_page=100", "GET")` when the list is short, or `orders_count` above zero as a stand-in when it is long (say which you used).
3. **Days since the change:** {{today}} minus the effective date.

## 5. Report

Open with one decision line, for example: "Your updated Policies & Procedures took effect on November 1. 1,214 of 1,860 active US reps have accepted it; 512 accepted the old version and 134 never accepted any. 41 of those are Gold or above, including 9 of your top 20 leaders."

Then:

- A table per agreement and country: active reps, accepted current, accepted older, never accepted, and the share accepted.
- The leaders and selling reps still owing, with rank, country, sponsor and which group.
- How many acceptances were confirmed by staff or an agent rather than the rep.
- One line: "Whether reps who haven't accepted are bound by the new terms is a question for your counsel; this shows who has and hasn't clicked."

Save the tables to `reports/agreement-reacceptance-{{today}}.md` with `write_file`, using names, ranks, countries and counts only.

## 6. Act, with approval

Offer the actions that apply. Propose each with `human_in_the_loop` (source `"agent"`, a short title, a fresh `suggestion_id` of the form `"fluid-api:<random>"`, and what it will do in plain words as `description`). END YOUR TURN after the cards. After approval, call the same request with `approval_id`.

1. **One company announcement**, per country and language: draft a short note saying what changed, why, the date it took effect and that reps accept it in their account. Show it first, then `fluid_api("/api/company/announcements", "POST", { "title": "<title>", "description": "<text>", "available_countries": [<country ids>], "active": true })`, and only if the user also wants a push, `fluid_api("/api/company/announcements/<id>/send_notification", "POST", { "country_ids": [<ids>] })`.
2. **Personal reminders**, for the reps the user picks (leaders and selling reps first): a short email naming the agreement, what changed in one sentence, and how to accept. Show the draft, then for each rep `fluid_api("/api/company/v2026-10/members/<member id>/contact-methods", "GET")` and skip anyone with email off; send with `fluid_api("/api/company/v2026-10/messages/email", "POST", { "member_id": "<member id>", "message_type": "transactional", "subject": "<subject>", "text": "<body>", "idempotency_key": "agreement-reaccept:<agreement id>:<member id>:{{today}}" })`. Report how many were sent and every refusal reason in plain words.
3. **Sponsor nudges**, for leaders with several reps still owing: one email per sponsor naming those reps and asking them to help, sent the same way. Name the reps only; never include their contact details.

Finish with what was sent and to how many, and the date to re-run (suggest one week). On the re-run, read the acceptances again and report who moved to **Accepted the current text** since the last report in `reports/`.
