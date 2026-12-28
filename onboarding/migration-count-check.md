---
name: Migration count check
description: After reps, customers and autoships are moved onto Fluid from another platform, compare them with the old system's export, list who is missing, doubled, without a sponsor or without a rep, find autoships that will decline on their first renewal because no card came over, and hand over a fix list.
icon: list-checks
---

# Goal

Prove that {{company.name}}'s move onto Fluid brought everyone across, as of {{today}}.

A platform import usually reports success. The gaps show up later: a rep whose sponsor didn't come over and who can't see their team, a customer who now belongs to no rep, someone imported twice with two emails, and the costliest one, autoships that came across without a saved card and decline on their first renewal. This skill compares Fluid with the old system's own export, record by record where it can, and says what to fix before customers and reps notice.

Run it after each import load, before the switch, and once more in the first week after. It only reads. It changes no member, customer, autoship or sponsor.

# Rules

- **Read only.** No writes. Every fix is listed for a person, or handed to the skill named in step 7.
- **The old system is the yardstick.** Every count shows the old system's figure, Fluid's figure and the gap. If the user only has totals, compare totals and say that names need an export.
- **Match on the old system's id first**, then on email (lower-cased, trimmed). Say how each record matched. Never match on name alone.
- **Plain words in the chat.** Name people, products and countries. No ids, paths, JSON or field names. Ids may go in the saved file, never contact details.
- **Never read or save card details.** You need only whether a person has a saved card, never its number, brand or expiry.
- **Caps.** Per-person lookups stop at 1,500 reps and 1,500 autoships, soonest first; say what was left for the next run.

# Steps

## 1. Ask what moved

Open one `steps` panel, prefilled from the last run if `migration/count-check-*.json` exists (`list_dir` then `read_file`):

- **What was moved** (multi_select): reps, customers, autoships.
- **The old system** (text_input): its name, such as Exigo, ByDesign or Shopify.
- **Old system export** (single_select): "Files in this project" or "I'll type the totals".
  - Files: ask for the path of each file (text_input). Expected columns, any order and any header spelling close to these: reps (`id`, `email`, `type`, `country`, `sponsor_id`, `status`), customers (`id`, `email`, `rep_id`, `country`), autoships (`id`, `customer_id` or `email`, `product` or `sku`, `next_bill_date`, `status`).
  - Totals: active reps, customers and active autoships, each by country if they have it (text_input).
- **Import date** (text_input, date): when the first load ran, so records created in Fluid after the switch aren't counted as extra.

Read each file with `read_file`. If a column can't be found, ask once which column holds it. Keep only active rows for reps and autoships unless the user says otherwise.

## 2. Read Fluid's reps

1. `fluid_api("/api/v2025-06/member-types", "GET")` and keep the slugs that are reps. If unclear, ask once in a `steps` panel.
2. `fluid_api("/api/v2025-06/reconciliation/external_ids?entity=members&only_external=false&limit=5000", "GET")`, following `next_cursor` as `cursor` until `external_ids` is empty. This lists every member's old-system id in a few calls; use it to find old ids that appear twice and to count members with none.
3. `fluid_api("/api/v2025-06/members?filter[member_type_slug][]=<slug>&filter[include_discarded]=false&page[limit]=100", "GET")` per rep slug, following `meta.pagination.next_cursor` as `page[cursor]`. Keep `id`, `external_id`, `email`, `member_type_slug`, `country_code`, `status`, `activity_status` and `created_at`.
4. For each rep (up to the cap, imported ones first), `fluid_api("/api/v2025-06/members/<id>", "GET")` for `sponsor`.
5. `fluid_api("/api/v2025-06/members/stats", "GET")` for the headline customer and active-autoship totals.

## 3. Read Fluid's customers

`fluid_api("/api/v2025-06/customers?page[limit]=100", "GET")`, following the cursor. Keep `id`, `external_id`, `email`, `orders_count`, `created_at` and `payment_methods` (only whether it is empty). For customers the export ties to a rep, and for a sample of up to 500 others, `fluid_api("/api/customers/<id>", "GET")` for `attributable_rep`.

## 4. Read Fluid's autoships

1. `fluid_api("/api/v2025-06/subscriptions?filter[status]=active&sort=created_at&page[limit]=100", "GET")`, following the cursor. Keep `id`, `member_id`, `customer_name`, `product_title`, `price`, `currency_code`, `next_bill_date` and `created_at`. `meta.stats.active_count` is the total.
2. Autoships carry no old-system id. Match each one to the export by its owner (the member's `external_id`, or email) plus product, and by next billing date within 3 days.
3. **Card check:** for each active autoship billing in the next 30 days (soonest first, up to the cap), `fluid_api("/api/v2025-06/members/<member_id>", "GET")` and note whether `payment_methods` is empty. Use the same read for every autoship of one member.

## 5. Optional: the back office

If the company keeps a back office connected through Fluid Connect, `fluid_api("/api/company/v2026-10/connect/integrations", "GET")`, then for each `fluid_api("/api/company/v2026-10/connect/integrations/<uuid>/status?range=7d", "GET")` for held, quarantined and skipped records. Held or quarantined members or customers are part of the gap; name the top failure categories in plain words. Skip this step if there is no integration.

## 6. Compare

Put every record in one group:

| Group | What it means |
|---|---|
| **Matched** | In both, by old id or by email |
| **Missing in Fluid** | In the export, not in Fluid. Give the likely reason where you can: a country not open on Fluid, an email already used by another member, held by the back-office sync |
| **Doubled** | Two Fluid records share one old id or one email |
| **Extra in Fluid** | Created in Fluid before the import date with no match. After the import date it's normal new business; count it, don't flag it |
| **Different** | Matched, but type, country or status differs |
| **No sponsor** | A rep with no sponsor in Fluid, other than the company's top account |
| **Wrong sponsor** | The sponsor's old id in Fluid isn't the `sponsor_id` in the export |
| **Customer without a rep** | The export names a rep, Fluid credits none or another |
| **Autoship missing** | An active autoship in the export with no match |
| **Date moved** | Next billing date shifted more than 3 days, already past, or more than a fifth of all autoships bill on one day |
| **No card, renews soon** | Active autoship billing in the next 30 days whose owner has no saved card |

## 7. Report and hand over

Open with one decision line, for example: "6,203 of 6,240 active autoships came over. The bigger issue: 412 of them bill in the next 9 days with no card on file, about $24,600 at risk. 18 reps have no sponsor."

Then:

1. A count table: reps, customers and autoships, old system against Fluid against gap, by country.
2. The groups in step 6 with counts, worst first: **No card, renews soon** (with the total renewal value in each currency, never adding currencies), **No sponsor** and **Wrong sponsor**, **Missing in Fluid**, **Customer without a rep**, **Doubled**, **Date moved**, **Different**.
3. Up to 25 names per group in the chat; the rest in the saved file.
4. What to do next, each in one line:
   - **No card, renews soon:** ask the old payment processor whether its card transfer to Fluid's processor is done; if cards won't move, ask the customers to add a card before their date. The Field Communications or Customer Experience team writes that note.
   - **Sponsors:** fix through the genealogy queue (`compliance/genealogy-change-queue`) or the import, never by hand without the owner's rule.
   - **Customers without a rep:** run `sales/orphaned-customer-handoff`.
   - **Missing and doubled:** re-run that part of the import, or merge with the import partner. Re-running this skill afterwards is safe.

Save `migration/count-check-{{today}}.json` (counts, groups, Fluid and old ids per row, the import date and the files read) and `migration/count-check-{{today}}.md` (the report) with `write_file`. Never write emails, phone numbers or card details to either file. Next run, compare with the last file and say which gaps closed.
