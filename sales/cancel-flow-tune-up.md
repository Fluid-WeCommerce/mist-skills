---
name: Cancel flow tune-up
description: Read what your autoship cancel flow saved and lost reason by reason, find the offers that don't fit the reason or cost more than they save, check that cancelling stays simple, then draft one change and test it against today's flow, with your approval.
icon: life-buoy
---

# Goal

Review {{company.name}}'s autoship cancel flow as of {{today}}: what customers see when they start cancelling, what each reason and each save offer did over the last 90 days, and whether the flow is fair. Then draft **one** change, publish it as a new version and test it against today's flow, only when the user approves.

In direct sales and social selling, most lasting revenue comes from autoship, and the cancel flow is the last moment to keep a customer who still likes the product. Subscription platforms usually report saving 15 to 30% of cancel attempts with a flow that matches the offer to the reason, and under 5% with one generic discount. The usual mistakes are:

- **The wrong offer for the reason.** A discount doesn't help a customer who has too much product; a skip, a delay or a slower frequency does. A swap fits "didn't like the product", a pause fits "taking a break". A discount fits "too expensive".
- **Saves that cost more than they keep.** A deep, repeating discount shown to every reason gives money away to customers who would have stayed for a skip.
- **A flow that traps people.** Hiding the way out or repeating offers turns a cancellation into a complaint, a dispute and a legal problem. California's auto-renewal law, for one, requires online cancellation in one step, allows a save offer only next to a clear cancel button, and requires notices before yearly plans renew.

Fluid's Subscription Pro cancel flow shows each reason with at most two offers, holds offers back from a customer who accepted one recently, publishes each change as a new version that never changes, and can split customers between two versions to test them.

At the end the user has:

1. A one-screen view of the flow today: each reason, its offers and the win-back email.
2. A reason-by-reason table for the last 90 days: sessions, saves, cancels, abandons and save rate, against the 90 days before.
3. Each offer's acceptance and what the flow gave away.
4. A fairness check.
5. One proposed change with why, and, if approved, the new version published and an experiment running against the old one.
6. A dated record in the project so the next run can call the experiment.

# Rules

- **Read first, write only with approval.** Steps 1 to 6 change nothing. The only writes are publishing a flow version, starting or stopping an experiment, and switching the cancel flow on, each gated by its own `human_in_the_loop` card. END YOUR TURN until the user clicks Approve.
- If a write is refused because the user turned on *Ask before making changes*, propose the exact title it returns with `human_in_the_loop`, END YOUR TURN, then retry the same call with `approval_id`. Never retry a refused write another way.
- **One change at a time.** Change one reason's offers (or the win-back) per run, so a test can show what caused the difference.
- **Never make cancelling harder.** Never hide every reason, never add an offer whose only purpose is delay, and never propose anything that stops a customer from cancelling once they confirm. Keep `contact_support` only where a person can genuinely solve the problem, such as a delivery issue.
- **Never touch a subscription.** This skill never cancels, pauses, skips or discounts a customer's autoship.
- **Never send reason labels.** Customers see Fluid's own wording for each reason in their language; Fluid refuses labels.
- **Talk in plain words.** Say "too much product" and "skip the next order", not codes, ids, paths or JSON.
- **Call a test only on enough customers.** Use the report's own sample check; below it, say the test needs more time.
- If a read is refused or a feature is off, say in plain words which part you couldn't check and carry on with the rest.

# Steps

## 1. Load the last run

Look for `cancel-flow-tune-up/` in the active project with `list_dir`. If there is an earlier run, read the newest file with `read_file` and keep the version it published, the experiment it started and the save rates it recorded. Ask the user, in a `steps` panel prefilled from the last run if there is one:

- **Save budget:** the most a save may give away. Options: nothing (skip, delay, pause, frequency, swap only), a one-time discount up to a percentage they name, or gifts too. Default: nothing.
- **Window:** the last 90 days (default) or the last 30.

Save the answers to `cancel-flow-tune-up/policy.md` with `write_file`.

## 2. Read the settings and the flow

1. `fluid_api("/api/subscription_pro/settings", "GET")`. Keep `active`, `lock_version`, `retention_offer_cooldown_days`, `annual_notice_days`, and from `features` the entries `cancel_flow`, `annual_renewal_notice` and `sms_reminders` (`setting`, `available`, `enabled`, `precondition_failure`).
2. If Subscription Pro isn't active (or the call returns 404), say so in one line and stop: there is no cancel flow to tune. If `cancel_flow` is off but available, say customers cancel with no reason or offer today, offer to switch it on in step 7 (it starts from Fluid's default flow, which only shows offers that cost nothing), and skip to step 6.
3. `fluid_api("/api/subscription_pro/retention_flow", "GET")`. Keep `version`, `default`, `reasons` (each `code` and `hidden`), `offers_by_reason` (each offer's `type` and `terms`), `win_back`, and `offer_types` (each `type`, `monetary`, `saves`, `available`).
4. Describe the flow in plain words, one line per shown reason: "Too much product: skip the next order, or delay 30 days". Say which reasons are hidden and whether the win-back email is on, when it goes and what it offers. For swap and free-gift offers, name the products with `fluid_api("/api/v202604/company/products/<id>", "GET")` only if the ids alone don't make sense to the user.

## 3. Read what the flow did

1. Work out the window from {{today}}: `from` is 89 days before (or 29 for 30 days), `to` is {{today}}. Then the previous window of the same length just before it.
2. `fluid_api("/api/subscription_pro/retention_report?from=<from>&to=<to>", "GET")` for each window. Keep `sessions` (started, with_reason, open, saved, cancelled, abandoned, save_rate), `reasons[]` with the same counts per `reason_code`, `offers[]` (`offer_type`, `shown`, `accepted`, `acceptance_rate`, and `gifts_not_delivered` for gifts), and `experiments[]`.
3. `fluid_api("/api/subscription_pro/retention_experiments", "GET")`. If one is running (the first, with `running` true), note its versions, split and start date.
4. Count all autoship cancellations in the window: `fluid_api("/api/subscriptions?status=cancelled&cancelled_start=<from>&cancelled_end=<to>&per_page=100", "GET")`, paging until done. Compare with the flow's cancelled sessions: the difference is cancellations that never went through the flow (made by the team, after payment retries ran out, or another way). Say how big it is. Don't list customers.

## 4. Find what to fix

Work through each shown reason with at least 20 sessions in the window. Mark it when:

- **Wrong offer:** the offers don't address the reason. Use this fit table: too much product → skip, delay or a slower frequency; too frequent → slower frequency or delay; too expensive → discount, or a slower frequency to spread the cost; didn't like the product → swap; not seeing results → swap, or contact support if a person can help; taking a break → pause or skip; shipping or delivery issue → contact support, delay; moving or life change → pause; switching brand → a discount at most; other → skip or pause.
- **No offer:** a shown reason with no offer at all.
- **Weak save:** save rate below 10% with 30 or more sessions, or down by a third against the previous window.
- **Offer nobody takes:** an offer type shown 30 or more times and accepted under 5%.
- **Over budget:** a monetary offer (discount or gift) deeper than the save budget from step 1, or a discount repeating for more renewals than the reason needs.
- **Gift problem:** `gifts_not_delivered` above zero. Check stock for the gift pool with `fluid_api("/api/inventory_levels?variant_ids=<ids, comma-separated>", "GET")`.
- **Abandons:** abandoned sessions above a quarter of sessions for a reason, which often means a confusing step. These customers' autoships usually keep renewing, so they may turn into refund requests or disputes.

Rank the marks by lost subscriptions (cancelled sessions on that reason), then by money given away.

## 5. Check it is fair

Report each line as OK or a problem, in plain words:

- **At least one reason is shown**, and no reason a customer commonly picks (10% or more of last window's sessions) is hidden.
- **At most one round of offers:** Fluid caps each reason at two offers; flag `contact_support` used as a second hurdle rather than real help.
- **Cooldown:** `retention_offer_cooldown_days` is set, so a customer isn't offered the same kind of save every month. Flag 0.
- **Yearly plans:** read `fluid_api("/api/subscription_plans", "GET")`. If any plan renews yearly, `annual_renewal_notice` should be on with `annual_notice_days` between 15 and 45. Flag it if not.
- **Renewal reminders:** whether reminders go out before each charge (`sms_reminders` and the reminder lead days). Not required everywhere; say "your call" rather than a problem.

Say this is a practical check, not legal advice, and that rules differ by state and country.

## 6. Decide the experiment

- If an experiment is running: read its arms from step 3. When `sample_sufficient` is true, say which version saved more, by how much and on how many sessions, and recommend stopping it and keeping the winner. If the variant won, it is already the latest published version, so stopping is enough. If the control won, the control must be published again as a new version after stopping. When the sample isn't sufficient, say how many more sessions it needs and stop here: don't draft a new change while a test runs.
- Otherwise pick the top mark from step 4 and draft **one** change to that reason's offers (or the win-back), within the save budget, using the fit table. Describe it before and after in one line each, why, and what it could cost: for a discount, the percentage times the average renewal for that reason's customers times the renewals it lasts, as an estimate.

## 7. Publish and test, with approval

Only when the user wants the change:

1. **Switch the cancel flow on (only if step 2 found it off):** `fluid_api("/api/subscription_pro/settings", "PATCH", { "lock_version": <from step 2>, "features": { "cancel_flow": true } })`, through a `human_in_the_loop` card titled "Turn on the autoship cancel flow". A 409 means the settings changed since you read them: read them again and propose again. A 422 names a precondition the company doesn't meet; explain it and stop.
2. **Publish the new version:** build the whole flow from step 2 (every reason code once, with its `hidden` flag, no labels) with only the one change, and call `fluid_api("/api/subscription_pro/retention_flow", "POST", { "expected_version": <version from step 2>, "reasons": [...], "offers_by_reason": {...} })`. Leave `win_back` out to keep the current one, unless the change is the win-back. Propose it with `human_in_the_loop` (source `"agent"`, title "Publish cancel flow version <version + 1>", a fresh `suggestion_id` of the form `"fluid-api:<random>"`, and the before and after lines as `description`). END YOUR TURN.
   - 409 means someone published since you read it: read the flow again, show what changed and propose again.
   - 422 names the problem (an offer type not available yet, a product that isn't active, a free gift while renewals bill the old way). Explain it in plain words and adjust.
3. **Start the test right after publishing,** so the new version doesn't reach everyone untested: `fluid_api("/api/subscription_pro/retention_experiments", "POST", { "control_version": <old version>, "variant_version": <new version>, "variant_percent": 50 })` through a card titled "Test cancel flow version <new> against <old>". If the old version is 0 (Fluid's default flow), it can't be a test arm: say the new version now runs for everyone and the comparison will be against the previous window instead.
4. **To stop a finished test:** `fluid_api("/api/subscription_pro/retention_experiments/<id>/stop", "POST")` through a card titled "Stop cancel flow test <id>".
5. Read the flow and the experiments back and confirm what customers now see.

Suggest the user tell customer care what the new offer is, so support answers match the flow.

## 8. Record and report

1. Write `cancel-flow-tune-up/{{today}}.md` with `write_file`: the policy, the flow as read, both windows' numbers by reason and offer, the marks from step 4, the fairness check, the change proposed, and what was published or started, with versions and experiment id.
2. Report in this order: one line with the decision (for example, "Too much product lost 57 of 61 customers on a 15% discount; testing skip-or-delay against it for half your customers"); the reason table (reason, sessions, saved, save rate, change from last window); the offers table (offer, shown, accepted); what the flow gave away; the fairness check, problems first; what was published or started; and, from an earlier run, what changed since then. Tell the user to run this again in about four weeks to read the test.
