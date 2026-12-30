---
name: Form answer themes
description: Read every answer to one of the company's forms or surveys over a window, group the free-text answers into ranked themes with counts and anonymous quotes, chart the choice questions, flag answers that report harm or a privacy request, and hand back a one-page readout with who should act on each theme.
icon: message-square-quote
---

# Goal

Turn the answers to one Fluid form (a customer survey, a new-rep check-in, an exit survey, an event RSVP, a post-purchase enrollment form) into a readout {{company.name}} can act on: what people said most, how many said it, how that changed, and who should own each theme. This skill only reads. It creates, edits, sends and deletes nothing.

Default window: the last 90 days up to {{today}}. If the user names a form or a window in their message, use theirs.

# Steps

## 1. Pick the form

1. If the user didn't name a form, call `fluid_api` `GET /api/forms?per_page=50` (newest first) and page with `page` until `pagination.total_pages`. `GET /api/forms/statistics` gives the company-wide response counts.
2. Show a short table of the forms with at least one response: title, type (post-purchase or general), status, countries, response count. Ask the user which one to read, with `steps` if the list is long. Stop until they pick.
3. `GET /api/forms/{id}` for the form itself, and `GET /api/forms/{id}/member_type_audience` to say who it is for (no audience means every member type).

## 2. Read the questions

1. `GET /api/forms/{id}/visualization`. Each item is one answerable question: `id`, `title`, `type`, `position`, `metadata.element_type`, `metadata.label`, `metadata.sensitive_info`, and its `form_responses`.
2. Sort the questions into three kinds:
   - **Choice questions** (select, radio, checkbox, rating, yes/no): counted, not themed.
   - **Free-text questions** (`input` or text areas where answers are sentences): themed.
   - **Identity and admin fields** (legal name, date of birth, address, tax id, file uploads, signatures, email, phone): **skip entirely**. Never quote, count or repeat them.
3. Skip every question with `metadata.sensitive_info: true`. Answers you see as `********` are masked on purpose: report only how many there were, never try to read them another way.

## 3. Read the answers in the window

1. `GET /api/forms/{id}/respondents?filterrific[sorted_by]=created_at_desc&per_page=100`, paging with `page` until a page's oldest `updated_at` is before the window start or you reach `pagination.total_pages`. Keep respondents whose `updated_at` falls in the window.
2. For each respondent keep `id`, `updated_at`, `form_completion_status` and the `response` items, matched to questions by `form_element_id`. Drop identity fields at once. Don't keep `respondent` names or emails.
3. `GET /api/forms/{id}/analytics` for completion counts and responses per month, to show the trend and the share that finished.
4. Also read the previous window of the same length, the same way, so each theme can show a change. If the form is newer than that, say so and skip the comparison.

## 4. Count and theme

1. **Choice questions:** for each one, the count and share of each answer, out of the people who answered that question. Compare with the previous window.
2. **Free-text questions:** read every answer and group them into themes, 3 to 8 per question, named in plain words ("box arrived damaged", "didn't know how to share my link"). One answer can carry more than one theme. Put answers that fit nothing into "other" and say how many.
3. For each theme: count, share of people who answered that question, change from the previous window, and up to three short quotes that show it. Quote word for word, with no names, emails, order numbers or anything else that identifies a person. If a quote would identify someone, paraphrase it and say so.
4. Treat any group with fewer than 10 answers as too small to trust. Show it, but label it, and don't build a recommendation on it alone.

## 5. Flag what isn't research

While reading, set aside (don't theme) and list separately, by respondent `id` and date only:

- **Possible harm:** an illness, injury, allergic reaction or product safety concern. Tell the user these need someone to follow up today. For a product problem across many people, suggest the `compliance/product-recall` skill.
- **Possible claims:** a rep promised income, a cure or a result, or pressured someone to buy or join.
- **Privacy requests:** asking to see, correct or delete their data, or to stop contact. Suggest the `compliance/privacy-request` skill.
- **Someone waiting for an answer:** a direct question or complaint that expects a reply.

## 6. The readout

Write it in chat, plain words, no ids except respondent ids in the flagged list:

1. **Headline:** the form, who it is for, the window, how many people answered, the completion share and the trend against the previous window.
2. **Flagged answers** (step 5), first, if any.
3. **Top themes:** a table across all free-text questions: theme, question, count, share, change, one quote. Ranked by count.
4. **Choice questions:** one compact table each.
5. **Who should act:** for each of the top five themes, the team or bot best placed to own it (for example shipping problems to whoever runs fulfillment, sign-up confusion to whoever runs enrollment, product complaints to the product owner), and the one question they need to answer.
6. **Close the loop:** a three-sentence "you said, we're doing" draft the company could send to the people who answered, for the theme it is most likely to act on. Say plainly it is a draft and nothing has been sent.
7. **Method note:** one line: windows used, number of answers read, questions skipped as identity or sensitive, and any group too small to trust.

Offer to save the readout as `reports/form-answer-themes-<form title>-{{today}}.md` in the active project with `write_file`. If the user wants the raw answers, tell them `POST /api/forms/{id}/export_csv` exports them, and run it only when they ask.

# Guardrails

- Read only. Never create, change, duplicate, send or delete a form, a respondent or a message in this skill.
- Never repeat identity fields, sensitive answers, names, emails or phone numbers in the readout or the saved file.
- Counts are facts; themes and owners are judgement. Say which is which.
- If the form has no answers in the window, say so, show the last date it had one, and stop.
