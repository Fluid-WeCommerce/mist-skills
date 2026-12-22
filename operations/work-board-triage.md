---
name: Work board triage
description: Triage the company's Fluid work board in one sitting — give every unfinished ticket an owner, a priority and a due date, surface work that has gone quiet or slipped, fold repeat tickets, answer what agencies are waiting on, and apply only the fixes you approve.
icon: kanban
---

# Goal

Get {{company.name}}'s work board (Cowork in the Fluid admin, the task board in Mist) back into shape as of {{today}}, in one sitting.

Every request the team, the bots and Mist raise lands on this board: page fixes, theme changes, new product pages, support questions, launch tasks. In a direct-sales or social-selling company most of it feeds a date the field is waiting for: a product launch, a convention, a new market, a promotion. A board drifts quietly. Tickets arrive with no owner, nobody sets a date, a question sits unanswered for a week, an agency's quote waits on someone's yes, and the same request gets filed three times. This skill finds all of that, recommends a fix for each item, and applies only what the user approves.

At the end the user has:

1. Every unfinished ticket with an owner, a priority and a due date, or a clear reason it has none.
2. A list of late work, quiet work and questions waiting on someone, with the person who owns the next step.
3. Repeat tickets folded into the ticket they repeat.
4. Every agency quote, revised quote and finished piece of agency work that is waiting on the company, with a recommendation.
5. A dated record in the project, so next week's run shows what changed.

# Rules

- **Read first, write only with approval.** Every change is one `fluid_api` write gated by `human_in_the_loop`. At most 5 approval cards per turn, then END your turn and wait for the clicks.
- **Every write names the version you saw.** Owner, priority and due date changes send the ticket's `lock_version` as `expected_version`; agency answers send `agency_request.version`. A 409 answers with the ticket as it is now: re-read it, check the change still makes sense, and propose it again.
- **The user answers agencies.** Accepting or declining a quote or revised quote, accepting finished work and asking for changes are each the user's own card. Never batch them. This skill never sends work to an agency, gives agency people store access, deletes a ticket or reopens accepted work.
- **"Quiet" needs evidence.** A ticket is quiet when its history shows no recorded change for longer than the window in step 1. Board moves are not recorded, so a card dragged across the board is not progress.
- **A quote is hours and a date, never money.** Don't state what an agency costs.
- **Only the people working a ticket move its status.** If the user wants a status changed on someone else's ticket, leave a comment for that person instead.
- **Talk in plain words.** Name tickets by title and people by name. Don't show ids, paths, statuses as code or JSON in the chat.
- If a read is refused, or the agency part answers 404 (the company doesn't have Cowork's agency features switched on), say in plain words which part you couldn't check and carry on with the rest.

# Steps

## 1. Load the last run and ask what's needed

1. Look for `work-board/` in the active project with `list_dir`. If there is an earlier run, read the newest `triage-*.json` with `read_file` and keep its settings and the tickets it flagged.
2. Open one `steps` panel titled `Work board triage`, prefilled from the last run if there is one, then END YOUR TURN and wait:
   - `quiet_urgent` — text_input: business days before urgent and high work counts as quiet. Default 5.
   - `quiet_other` — text_input: the same for medium, low and unprioritized work. Default 10.
   - `due_soon` — text_input: business days ahead that count as due soon. Default 3.
   - `launches` — text_input, `skippable: true`: launches or dates the work has to meet, one per line (for example "Spring launch: 2027-02-15").
   - `owners` — text_input, `skippable: true`: who owns which kind of work (design, technical changes and bugs, support, content), so unowned tickets get a sensible suggestion.
   - `nudges` — single_select: id `comment`, "Leave a short comment on each ticket waiting on someone"; id `report_only`, "Just list them for me".
3. Save the answers to `work-board/settings.json` with `write_file`.

## 2. Read the board

1. `fluid_api("/api/v202604/multiplayer/tasks?filter[exclude_status]=review,skipped&sort=due&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]` until it is empty. This is the unfinished work. Keep for each ticket: `id`, `title`, `description`, `status`, `priority`, `due_on`, `kind`, `assignee`, `agency_request`, `plan`, `mist_confidence`, `lock_version`, `created_at` and `updated_at`.
2. `fluid_api("/api/v202604/multiplayer/tasks?filter[status]=review&page[limit]=100", "GET")`, same paging: finished work waiting for someone to look at it.
3. If both are empty, say the board is clear in one line, save the record and stop.
4. `fluid_api("/api/v202604/multiplayer/task-assignees", "GET")` for the people who can own work (at most 20 per read; add `?query=<name>` to find someone the user named in `owners`).

## 3. Find what needs attention

Work through the unfinished tickets and sort each into the groups below. A ticket can be in more than one.

1. **Missing basics.** No `assignee`, no `priority` or no `due_on`. For each, suggest:
   - an owner: the person the `owners` answer names for its `kind`, else the person who owns most open work of the same kind;
   - a priority: urgent if it blocks checkout, sign-in or a launch in the next `due_soon` days; high if it blocks a named launch; medium otherwise; low for nice-to-haves;
   - a due date: the last safe day before the launch it serves, else 10 business days from today for medium and 20 for low.
2. **Late and due soon.** `due_on` before {{today}}, or within `due_soon` business days and still `open`.
3. **Quiet.** For tickets that are started or waiting (`in_progress`, `needs_info`) or open with an owner and older than the window, read `fluid_api("/api/v202604/multiplayer/tasks/<id>/history?page[limit]=5", "GET")`. The newest entry's time is the last recorded change; with no entries, use `created_at`. Quiet means more business days than `quiet_urgent` or `quiet_other` allow. Read history for at most 60 tickets, the oldest `updated_at` first, and say if you stopped there.
4. **Waiting on someone.** `needs_info` tickets: the owner of the next step is the ticket's `assignee`, else its creator.
5. **Finished, not closed.** Tickets from step 2.2 with no recorded change for 3 business days.
6. **Repeat tickets.** A ticket whose `mist_confidence` names a likely duplicate, with the assessment id. Also flag pairs whose titles match closely; for those you can only recommend, since Fluid merges only the pairs Mist named.
7. **Waiting on an agency or on you.** Tickets with an open `agency_request` (`state` `sent`):
   - `stage` `quoted`: the agency's quote waits for the company. Show `quote.hours`, `quote.deliver_on` and `quote.note`, and whether the date misses a launch from step 1.
   - a `revised_quote` present: show old and new hours and dates side by side.
   - `stage` `done_proposed`: finished work waits for sign-off. Read the ticket's `description` and `plan` and, where the work is on the storefront, look at it with `web_fetch` or the preview; say step by step what matches the request and what doesn't.
   - `delivery_overdue` true: the agency is past its promised date.
   - `changes_round` 2 or more: the request has bounced; suggest a clearer description before another round.
   - `stage` `requested` for more than 3 business days since `sent_at`: still no quote.
8. **Load.** Count unfinished tickets, and urgent and high ones, per owner. Flag anyone holding more than twice the team's median.

## 4. Report

Lead with one line: unfinished tickets, how many need attention, and the single most urgent item. Then short tables in this order, leaving out empty ones:

1. Waiting on the company from an agency (quotes, revised quotes, finished work), with your recommendation for each.
2. Late and due soon.
3. Missing basics, with the suggested owner, priority and date.
4. Waiting on someone, and quiet work, with who owns the next step and since when.
5. Repeat tickets.
6. Finished, not closed.
7. Load per person.

Each row: the ticket title, the person, the date, and one plain reason.

## 5. Apply approved fixes

Offer to apply the suggestions in this order, up to 5 cards per turn. For each write:

1. Call it **without** `approval_id` to get the exact approval title:
   - Owner: `fluid_api("/api/v202604/multiplayer/tasks/<id>/assignee", "PUT", { "assignment": { "assignee": { "kind": "user", "user_id": <user id> }, "expected_version": <lock_version> } })`
   - Priority: `fluid_api("/api/v202604/multiplayer/tasks/<id>/priority", "PUT", { "priority_change": { "priority": "<urgent|high|medium|low>", "expected_version": <lock_version> } })`
   - Due date: `fluid_api("/api/v202604/multiplayer/tasks/<id>/due-on", "PUT", { "due_change": { "due_on": "YYYY-MM-DD", "expected_version": <lock_version> } })`
   - Fold a repeat Mist named: `fluid_api("/api/v202604/multiplayer/tasks/<id>/assessments/<assessment_id>/merge", "POST", { "expected_version": <lock_version> })`, or `.../dismiss` with no body when the user says it isn't a repeat.
   - Accept a quote: `fluid_api("/api/v202604/multiplayer/tasks/<id>/agency-request/accept-quote", "POST", { "agency_request": { "expected_version": <agency_request.version> } })`; decline with `.../decline-quote`, the same body.
   - Answer a revised quote: `.../agency-request/accept-revision` or `.../decline-revision`, the same body.
   - Accept finished work: `.../agency-request/accept-work`, the same body. Ask for changes: `.../agency-request/refuse-work` with `{ "agency_request": { "reason": "<what to change, specific enough for the agency to act on>", "expected_version": <agency_request.version> } }`.
2. Propose it with `human_in_the_loop` (source `"agent"`, that title exactly, a fresh `suggestion_id` of the form `"fluid-api:<random>"`, and your one-line reason as `description`). Owner, priority and date for the same ticket go on separate cards, because each write moves the ticket's version; propose the next one after the first is applied, with the new `lock_version`. END YOUR TURN.
3. After the user approves, call the same write again with the same body plus `approval_id`, and read the ticket back with `fluid_api("/api/v202604/multiplayer/tasks/<id>", "GET")` to confirm. On a 409, re-read and propose again. On a 403 that says the status or ticket isn't the user's to change, leave a comment for its owner instead (step 6). On a 422 for an agency answer, the request moved on; re-read it and tell the user where it stands now.

## 6. Nudge the people waiting (if `nudges` is `comment`)

For each ticket waiting on someone, quiet, or with an agency late or still to quote:

1. `fluid_api("/api/v202604/multiplayer/tasks/<id>/channel", "POST")` returns the ticket's comment channel and its `uuid_v7`.
2. Read the newest comments with `fluid_api("/api/v1/messaging/conversations/<uuid_v7>/messages", "GET")`. Skip the ticket if someone already asked within the quiet window.
3. Draft one short comment that names what the ticket needs and by when, for example "Maria, this needs the bundle price for Canada to move. Could you add it by Thursday?" Show all drafts together and post only the ones the user approves, each with `fluid_api("/api/v1/messaging/conversations/<uuid_v7>/messages", "POST", { "message": { "body": "<the comment>" }, "client_message_id": "work-board-<ticket id>-{{today}}" })` through `human_in_the_loop`. The `client_message_id` keeps a retry from posting twice. Nothing about budgets or opinions of the agency goes in a comment the agency can read.

## 7. Save the record

Write `work-board/triage-{{today}}.json` (counts per group, each flagged ticket's id, title, group and what was decided) and `work-board/triage-{{today}}.md` (the report from step 4 plus what was applied) with `write_file`. If there was an earlier run, end with one line comparing: tickets missing basics, late and quiet, then and now.

Finish with what was fixed, what is waiting on whom, and the next date on the board that is at risk.
