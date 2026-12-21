---
name: Income disclosure statement
description: Build the yearly income disclosure statement from your commission export and Fluid's rep records — every rep who took part, how many earned nothing, the median and range by rank, what it cost to join — check it against last year, and save a plain-language draft for counsel, without publishing anything.
icon: scale
---

# Goal

Build {{company.name}}'s income disclosure statement for one calendar year (by default, the last full year before {{today}}).

An income disclosure statement tells people thinking of joining what reps really earned. Regulators read it closely. In a 2024 staff report on 70 of these statements, the FTC found most participants earned $1,000 or less a year and many earned nothing, and that many statements hid this by counting only "active" reps, leaving terms undefined, or leading with top earners. Its business guidance says presenting atypical earnings as typical is likely misleading. So this skill counts **everyone** who could have earned in the year, puts the share who earned nothing and the median first, defines every term, and shows what it cost to join.

Fluid knows who the reps were, their ranks, countries, join dates and starter kits. What each rep was paid lives in the commission system, so the user supplies that as a file. The skill reads, computes and writes files in the project. It publishes nothing; at most it creates an unpublished draft page with the user's approval.

# Rules

- **Read first, write only with approval.** The only Fluid write is an optional draft page in step 8, gated by `human_in_the_loop`.
- **No one's pay in the chat or in a file.** Work with individual earnings in memory only. Every output is a count, share, median, average or range for a group. Never write a name, email, member id or one person's earnings anywhere. A group with fewer than 5 people is merged into the next rank down, and the statement says so.
- **Include everyone.** Every rep who was enrolled at any point in the year counts, including those who joined late, left, went inactive or earned nothing. Never drop zeros to improve a figure.
- **Gross, and say so.** Commission figures are before the rep's own costs. Always say that, and show the known costs of joining next to them.
- **Not legal advice.** Say the draft is for the company's counsel to review before anyone sees it. Don't promise it satisfies any rule.
- **Plain words.** Name ranks, countries and amounts. No ids, paths, JSON or field names in the chat.
- If a call is refused, say in plain words that the user's role can't read that and carry on with what you have. Never retry another way.

# Steps

## 1. Gather the inputs

1. `list_dir` on `income-disclosure/` in the project. Note any earnings file (`.csv`) and any earlier year's folder.
2. Ask the user in one short message, with defaults:
   - **Year:** the last full calendar year.
   - **Earnings file:** the path to an export from their commission system for that year, one row per rep, with a rep identifier (Fluid member id, the rep's external id or email) and total paid for the year (all commissions and bonuses, before any deductions). A paid rank and a currency column are used if present. If they don't have one, say exactly which columns to export and stop until they add it.
   - **Who counts as a rep:** suggest the member types whose `rep_eligible` is true from `fluid_api("/api/v2025-06/member-types", "GET")`, by name.
3. `read_file` the earnings file. Report the row count, total paid and currencies found. Don't echo rows.

## 2. List everyone who took part

1. `fluid_api("/api/v202506/ranks", "GET")` for rank names.
2. For each chosen member type, `fluid_api("/api/v2025-06/members?filter[member_type_slug]=<slug>&filter[created_at_to]=<year end>&filter[include_discarded]=true&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]` until it is null. Keep `id`, `external_id`, `email`, `country_code`, `created_at`, `activity_status` and `discarded_at`.
3. Drop only reps who left before the year began: `discarded_at` before 1 January of the year. Everyone else counts, active or not. Say how many you dropped and why.
4. **Current rank** (only if the file has no paid rank): for each rank, `fluid_api("/api/v2025-06/members?filter[rank_id]=<rank id>&filter[member_type_slug]=<slug>&filter[include_discarded]=true&page[limit]=100", "GET")`, paged the same way, and map each member to it. Say in the statement that rank is the rank held at year end, not the highest reached.
5. **Countries:** `fluid_api("/api/settings/company_countries", "GET")`. Build one statement per currency. If the user sells in several countries with one currency, offer a combined statement plus a country split.

## 3. Match earnings to reps

1. Match each file row to a member by member id, then `external_id`, then email (`fluid_api("/api/v2025-06/members/find?email=<email>", "GET")` only for rows the first two didn't match).
2. Reps with no row earned **$0**.
3. Rows that match no rep: report the count and their total. Ask whether they are reps under another member type (then add that type and go back to step 2), customers paid a referral reward (leave out and say so), or errors. Never silently drop money from the statement.

## 4. Compute the figures

For each statement (per currency), over **all participants**:

- Participants, how many were paid anything, and the **share paid nothing**.
- **Median** annual earnings across everyone, zeros included, then the average, and the 75th, 90th and 99th percentiles.
- How many earned under $1,000, $1,000–$9,999, $10,000–$49,999, $50,000–$99,999 and $100,000 or more, as counts and shares.
- **By rank** (paid rank, or year-end rank): participants, share of all participants, share paid nothing, median, average, low and high. Merge any rank with fewer than 5 people into the next rank down.
- **By time in the business:** joined during the year vs. joined before it, each with median and share paid nothing.
- **Top earners:** the share of all commission paid that went to the top 1% and top 10% of participants.

Use the currency of the file; never add different currencies together.

## 5. Show what it cost to join

1. `fluid_api("/api/v202604/company/enrollment-packs", "GET")` and `fluid_api("/api/v202604/company/enrollment-packs/<id>", "GET")` for each active starter kit's name and price, by country where priced differently.
2. Ask the user for any other required costs (a yearly renewal fee, a monthly minimum order to stay qualified, a website or app fee). Don't guess them.
3. Put these beside the earnings figures: "Starter kits cost $99 to $499. The median participant earned $0." Say that reps' other costs (samples, travel, phone, events) aren't counted and that the figures are before any of them.

## 6. Compare with last year and what's published

1. If `income-disclosure/<last year>/figures.json` exists, compare each headline figure and rank row with it and note anything that moved by more than 5 points or 25%.
2. `fluid_api("/api/v202604/company/pages?q=income&page[limit]=50", "GET")`. If a published income disclosure page exists, read it with `fluid_api("/api/v202604/company/pages/<id>", "GET")` and note any figure in it that this year's numbers no longer support, and any of these warning signs: counting only "active" or "qualified" reps, no share earning nothing, no median, undefined terms ("income", "active", "earnings"), top-rank figures before the typical ones, or lifestyle photos. Leave legal judgement to counsel.

## 7. Write the draft

Write these files with `write_file` (aggregates only):

- `income-disclosure/<year>/statement-draft.md`: the statement in plain words, typical figures first:
  1. One sentence on who is counted ("everyone enrolled as a rep at any time in <year>: 4,812 people").
  2. The share paid nothing and the median, in the first lines.
  3. The earnings bands table, then the by-rank table, then time in the business.
  4. What it cost to join (step 5), and that figures are gross, before the rep's own costs.
  5. Definitions: participant, paid, rank, gross earnings, the year.
  6. A line that results vary and depend on each person's effort and circumstances, and that these are not a promise of earnings.
- `income-disclosure/<year>/figures.json`: every figure above, the inputs used (year, member types, rank source, currency, file row count, unmatched rows and their total) and {{today}}, so next year can compare.
- `income-disclosure/<year>/review-notes.md`: what was assumed or merged, unmatched rows, changes from last year, and the warning signs from step 6 — the list for counsel.

## 8. Report, and offer a draft page

Open with one decision line, for example: "In 2026, 4,812 people were reps at some point. 61% were paid nothing; the median rep earned $0 and the average $412. Starter kits cost $99 to $499. The draft and the notes for your counsel are in income-disclosure/2026."

Then the headline table, the three biggest changes from last year, and anything in the published page the new figures don't support.

Offer one action: create the statement as an **unpublished draft page** for counsel to edit. Propose it with `human_in_the_loop` (source `"agent"`, title "Create a draft income disclosure page for <year>", a fresh `suggestion_id` of the form `"fluid-api:<random>"`, and a plain description saying it stays a draft). END YOUR TURN. After approval, call `fluid_api("/api/v202604/company/pages", "POST", { "page": { "title": "Income Disclosure Statement <year>", "status": "draft", "description": "<one-line summary>" } })` with the `approval_id`, then read it back with `fluid_api("/api/v202604/company/pages/<id>", "GET")` and confirm it is still a draft. The page's body lives in its theme template, so tell the user to paste the approved text from `statement-draft.md` into it in the page editor. Never publish it or change the published page.

Finish by suggesting the user send `review-notes.md` and the draft to their counsel, and run this again each January.
