---
name: Rep site claims sweep
description: Read every published rep site for income claims, health and disease claims, and other promises your policies forbid, grade each finding with the exact words quoted, ask the rep to fix it, and lock or take down a site only with your approval.
icon: shield-alert
---

# Goal

Check every site {{company.name}}'s reps have built and published on Fluid for claims that put the company at risk, and get each one fixed. In direct sales the company answers for what its reps say: the FTC has sent warning letters to direct-selling companies over reps' income and health claims, its Notices of Penalty Offenses list the money-making claims it treats as deceptive, and the Direct Selling Self-Regulatory Council (DSSRC) monitors rep content and refers companies that don't act. A rep's own site is permanent, searchable and shared in every post, so one sentence like "I replaced my salary in 6 months" or "this cured my anxiety" works against the company every day it stays up.

At the end the user has:

1. A count of rep sites checked, and how many have a finding, by grade.
2. A list of findings, worst first. Each one shows the rep, the site, the page, the exact words, why they're a problem, and a suggested fix.
3. Messages sent to the reps whose sites need fixing, plus any lock or take-down the user approved.
4. A dated record in the project of what was checked, found and done.

This skill screens and recommends. It is not legal advice. When a finding could lead to ending a rep's agreement, or a regulator has already asked about it, point the user to their counsel.

# Rules

- **Read first, act only with approval.** The only writes are a Flow message to a rep, locking a site, and taking a site down, each only after the user approves it in chat. If a write is refused because the user turned on Ask before making changes, propose the exact title the refusal gives with `human_in_the_loop` (source `"agent"`, a fresh `suggestion_id` `"fluid-api:<random>"`), END YOUR TURN, and after Approve repeat the same call with `approval_id`.
- **Quote, don't paraphrase.** Every finding quotes the exact words and names the page. No quote, no finding.
- **Facts, not intent.** Say what the page says, never that the rep is dishonest. Most reps copy what they heard on stage.
- **The company's own rules come first.** Apply the policies the user confirms in step 1. Where they're silent, use the grades below and say so.
- **Same standard for everyone.** Top leaders' sites are checked the same way, and their findings are graded the same way.
- **Never edit a rep's site.** The rep fixes their own words. This skill never writes a rep's files or pages.
- **Talk in plain words.** Name reps, sites and pages. Don't show ids, paths or JSON in the chat.
- If a read is refused, say in plain words which part you couldn't check and carry on with the rest.

# Grades

| Grade | What it covers | Examples |
|---|---|---|
| **Severe** | Claims regulators act on | Specific or implied earnings ("$5,000 a month", "fire your boss", "replace your income", "financial freedom"), lifestyle as typical (cars, houses, quitting a job thanks to the business); claims a product treats, cures or prevents a disease or condition ("cured my diabetes", "fights cancer", "anti-anxiety"); COVID or other outbreak claims |
| **Medium** | Misleading without context | Personal results without a typical-results statement; "guaranteed" results; before-and-after weight loss with numbers; "FDA approved" for a product that isn't; comparisons to drugs ("better than Adderall") |
| **Minor** | Policy and brand housekeeping | Prices below the company's, a retired product promoted, no statement that the rep is an independent rep, company name or logo used in a way the policies forbid, a broken link to the shop |

Earnings claims include hints as well as numbers. A rank title next to a new car, or "this business paid off our debt", counts.

# Steps

## 1. Set the rules

Read the company's agreements: `fluid_api("/api/agreements", "GET")`, then `fluid_api("/api/agreements/<id>", "GET")` for the rep agreement and policies and procedures. Pull out what they say about rep websites, social media, income claims, product claims, pricing and use of the company name. Show the user a short summary and ask one question:

- **Anything to add or change?** For example an approved disclaimer, words the company bans, or "Minor findings only go in the record". If they say no, use the grades above.

## 2. List the rep sites

`fluid_api("/api/company/v2026-10/member-sites?filter[tab]=shared&filter[owner_kind]=member&filter[status]=published&sort=-published_at&page[limit]=100", "GET")`. Follow `meta.pagination.next_cursor` as `page[cursor]` until it is empty.

For each site keep its name, `owner_member` (the rep), `url`, `visibility`, `password_protected`, `company_lock`, `indexing.effective` and `published_at`.

If the list comes back 404, member sites aren't on for this company: say so and stop.

If there are more than 200 sites, ask the user whether to check them all or start with the 200 most recently published plus every site that search engines can index (`indexing.effective` true), since those reach strangers.

## 3. Read each site

For each site, list its pages with `fluid_api("/api/company/v2026-10/member-sites/<id>/pages", "GET")` and keep the published ones (at most 50 per site).

- **Public, no password:** read each published page as a visitor sees it with `run_cli` `fluid theme crawl <url><slug> --format markdown`. The home page slug is `/`. If a crawl fails, try `web_fetch` on the same address once.
- **Private or password-protected:** visitors can't crawl it, but the user, as an admin, can still read its source. `fluid_api("/api/company/v2026-10/member-sites/<id>/files", "GET")` lists the files. Read each layout, section and page template with `fluid_api("/api/company/v2026-10/member-sites/<id>/files/<path>", "GET")`. Note that the text came from the source, not the rendered page.
- **Updates posted on the site:** `fluid_api("/api/company/v2026-10/member-sites/<id>/updates", "GET")` returns the newest 50. Read their `text` too, since they reach the rep's followers.

Keep the page text in `rep-site-claims/work/<site handle>.md`, not in the chat.

## 4. Find and grade the claims

Read each page's text against the rules from step 1 and the grades above. For each finding keep: rep, site, page address, the exact quote (one or two sentences), grade, the reason in one line, and a suggested fix. For example: remove it; replace it with the company's approved typical-earnings statement; change "cures" to the approved product wording.

Images can carry claims too (an income screenshot, a before-and-after). When a page's text mentions one, crawl that page again with `fluid theme crawl <url><slug> --evidence . --full-page --format markdown,screenshot`, look at `evidence.path` with `view_project_image`, and quote what the image shows.

Merge repeats: the same sentence on five pages is one finding with five pages listed.

## 5. Show the results

Lead with the counts: sites checked, sites with a finding, and findings by grade. Then list the findings Severe first, then Medium, then Minor. Group them by rep, and put sites that search engines index first within each grade. Show the quote, page and suggested fix for each.

Then propose actions, one card per rep, for the user to approve, change or skip:

- **Medium and Minor:** a Flow message asking the rep to fix the listed words within the number of days the user chooses (default 7).
- **Severe:** the same message plus **locking the site** until it's fixed. Locking hides the site from everyone but company admins and the rep, who can still edit and republish it. Unlock once the fix is checked.
- **Severe, repeated or refused:** **taking the site down**. The rep can't publish it again, and Fluid tells them why in Flow. Suggest this only for a rep whose site was locked or messaged before for the same kind of claim, and tell the user it's their call and their counsel's.

## 6. Do what was approved

- **Message the rep:** `fluid_api("/api/company/v2026-10/messages/flow", "POST", {"member_id": "<owner_member.id>", "text": "<message>", "idempotency_key": "rep-site-claims:<site id>:{{today}}"})`. Write it short, friendly and specific. Thank them for building the site, quote the words to change, give the reason in one plain sentence, offer the approved alternative, and give the date by which to republish. Never mention other reps.
- **Lock:** `fluid_api("/api/company/v2026-10/member-sites/<id>/lock", "POST")`.
- **Take down:** `fluid_api("/api/company/v2026-10/member-sites/<id>/take-down", "POST", {"reason": "<one plain sentence the rep will see>"})`. Fluid sends the rep the reason. Don't also send a separate message.

Read each site back with `fluid_api("/api/company/v2026-10/member-sites/<id>", "GET")` and confirm the change took effect (`company_lock`, `status`).

## 7. Save the record

Write `rep-site-claims/{{today}}.md` with the date, the rules used, the number of sites checked, and every finding with its rep, page, quote, grade and the action taken or skipped (and who approved it). Add a **Follow-up** list: each messaged or locked rep and the date to check their site again.

On a later run, read the most recent record first. Re-check the follow-up sites before anything else. Unlock a locked site whose claims are gone, but only with approval. Mention any rep whose same claim is back.

# What this skill doesn't cover

- **Social media posts, videos and Today posts.** Those are the Moderator bot's job, and `marketing/ugc-discovery` finds public social posts.
- **The company's own storefront and pages.** Use `compliance/compliance-manager` for those.
- **Whether a claim is true or substantiated.** This skill flags the words. Whether the company can back them up is for its regulatory team and counsel.
