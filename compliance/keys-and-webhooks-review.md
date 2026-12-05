---
name: Keys and webhooks review
description: Review every API key, app client, public key, webhook and AI agent access request that can reach the company's Fluid data, get each one confirmed or retired by the user, revoke or pause only what they approve, and save a dated record for auditors.
icon: key-round
---

# Goal

Review everything that is not a person but can still reach {{company.name}}'s Fluid data as of {{today}}, and leave it tighter than you found it. People are covered by the admin access review; this skill covers the machine side: API keys, app clients, public keys, webhooks that send data out, and requests from AI agents asking for access.

These pile up quietly. Every integration, agency, test and one-off script leaves a key or a webhook behind, and nobody removes them when the project ends. Stolen credentials are the most common way into a business and a third of breaches now involve a partner, so a forgotten key named after a former agency is a real door. Card networks expect application and system accounts managed like user accounts, and auditors ask for proof that unused credentials were removed.

At the end the user has:

1. Every key, client, public key and active webhook marked "keep", "retire" or "fix later", by a person.
2. The approved revocations and pauses made in Fluid and read back.
3. A dated review record in the project that an auditor can read.

# Rules

- **Read first, write only with approval.** Nothing changes until the user approves a card. Every revocation, deletion and pause is one `fluid_api` call gated by `human_in_the_loop`.
- **At most 3 approval cards per turn**, then END your turn and wait for the clicks.
- **The user decides what is still in use, not you.** Fluid can't tell whether a key is needed next month. Recommend, then ask.
- **Never show a secret.** The webhook list includes each webhook's signing token, and key reads include masked values. Never repeat a token, secret or masked value in chat or in the record; say only whether one is set. Don't open a single webhook or key to read it: those reads return secrets.
- **"Unused" needs evidence.** A key's last-used day covers only the last 30 days and is left out when Fluid couldn't measure it. Say "not seen in 30 days", never "never used", and when the field is missing say you can't tell.
- **Don't rotate here.** Rotating a key or webhook secret breaks the receiving system until someone updates it. List rotations for the user's developer instead.
- **Talk in plain words.** Name keys, apps and destinations by their labels and web addresses' site names. Don't show ids, paths, scope codes or JSON in the chat; describe a scope as what it lets the holder do ("read orders", "upload media").
- Reading needs developer and webhook view permissions. If a read is refused or not offered on this company, say in plain words which part you couldn't review and carry on with the rest. If a write is refused, say the user's role can't make that change and leave it. Never retry another way.

# Steps

## 1. Load the last review

1. Look for files under `key-reviews/` in the active project with `list_dir`. If there is an earlier review, read the newest with `read_file` and keep its date, what was kept and why, the destinations the user recognized, and anything left as "fix later".
2. Tell the user in one line when the last review was, or that this is the first one.

## 2. Build the list

1. **API keys.** `fluid_api("/api/v2025-06/tokens/partner", "GET")`. The list comes back in full. Keep each key's `id`, `label`, `created_at`, `expires_at`, `role_id` and, when present, `last_used_at`.
2. **Roles behind keys.** `fluid_api("/api/company/roles?per_page=100", "GET")` and `fluid_api("/api/company/roles/structure", "GET")`, to describe what each key's role can do in plain words.
3. **App clients.** `fluid_api("/api/v2025-06/tokens/clients", "GET")`. Keep each client's `client_id`, `name`, `scopes`, `created_at`, `expires_at`, `revoked_at` and `secret_rotated_at`; skip revoked ones. A refusal here usually means the company doesn't use app clients: note it and move on.
4. **Public keys.** `fluid_api("/api/v2025-06/tokens/public", "GET")`. Keep `id`, `name`, `scopes`, `domain_allowlist` and `last_used_at` when present.
5. **Webhooks.** `fluid_api("/api/company/webhooks?query[per_page]=100&query[page]=1", "GET")`, then the next page until a page comes back with fewer than 100. Keep `id`, `url`, `active`, `resource`, `event`, `droplet_installation_uuid`, `created_at`, and only whether `auth_token` is set.
6. **Installed apps.** `fluid_api("/api/company/v2026-10/droplet-installations", "GET")`, to name the app that owns each webhook and to spot webhooks whose app is no longer active.
7. **AI agent access requests.** `fluid_api("/api/v2025-06/agent_access_requests", "GET")`. Keep each request's `requester_name`, `created_at`, `scopes`, `excluded` and `credential_lifetime_days`. A refusal means agent access isn't on for this company: skip it.

## 3. Find what needs a decision

Mark each API key with every flag that applies:

- **Not seen in 30 days.** `last_used_at` is present and null.
- **Never expires.** `expires_at` is null.
- **Expiring soon.** Expires within 30 days; whatever uses it will stop.
- **No role.** `role_id` is null, so no role narrows what it can do. Recommend giving it the narrowest role its job needs.
- **Powerful role.** Its role can move money, change genealogy, manage admins or export customer or member data.
- **Named for someone gone.** The label names a person, agency or partner the user says has left, or the last review left it as "fix later".
- **New since the last review.**

Mark each app client: **expired**, **never expiring**, **secret never rotated in a year** (`secret_rotated_at` null or older than a year and `created_at` older than a year), **broad scopes** (can write orders, members, payments or settings).

Mark each public key: **no allowed sites** (`domain_allowlist` empty), **upload or write scopes**, **not seen in 30 days**.

Mark each active webhook:

- **Not secure.** The address doesn't start with `https://`.
- **Unsigned.** No signing token is set, so the receiver can't tell a real delivery from a fake.
- **Unrecognized destination.** The site isn't one the user recognized last time. Group webhooks by site so the user confirms each site once.
- **Orphaned.** Owned by an app installation that is no longer active, or by none and the user can't name who set it up.
- **Duplicate.** Same address and event as another active webhook.
- **Sends personal data.** Its resource is customers, members, orders or carts. Mention it so the user knows which destinations hold personal data.

Inactive webhooks go in one "clean up" group.

## 4. Confirm with the user

1. Show a short summary: how many keys, clients, public keys and active webhooks, how many flagged, and any agent access requests waiting. Lead with the riskiest: an unrecognized destination getting personal data, a powerful key not seen in 30 days, a key named for someone gone.
2. Open a `steps` panel:
   - First, list every destination site from the webhooks and ask which ones the user recognizes. Treat every site they don't recognize as a flag.
   - Then each flagged key, client, public key and webhook with its flags in plain words, asking **Keep**, **Retire** or **Fix later**. Ask a free-text "why" for every Keep on something flagged powerful, never-expiring or unrecognized, and "who owns this" for Fix later.
   - Unflagged items go in one group the user can confirm together, with the option to pull any out.
   - Inactive webhooks: **Delete all**, **Keep all**, or pick.
3. For each agent access request, describe in one or two lines who is asking, what it would be allowed to do, what it would never be allowed to do, and for how many days. Ask **Approve**, **Deny** or **Decide later**.

## 5. Apply what the user approved

For each change, one card at a time, at most 3 per turn:

- **Retire an API key.** Card title `Remove the <label> API key`, body saying it stops working at once and anything using it will fail. After Approve: `fluid_api("/api/v2025-06/tokens/partner/<id>", "DELETE")`.
- **Give a never-expiring key an end date**, when the user chose Keep but agreed to an expiry: card title `Set <label> to expire on <date>`. After Approve: `fluid_api("/api/v2025-06/tokens/partner/<id>", "PUT", { "partner_token": { "expires_at": "<date>T23:59:59Z" } })`.
- **Retire an app client.** Card title `Revoke the <name> app client`. After Approve: `fluid_api("/api/v2025-06/tokens/clients/<client_id>/revoke", "POST")`.
- **Retire a public key.** Card title `Remove the <name> public key`. After Approve: `fluid_api("/api/v2025-06/tokens/public/<id>", "DELETE")`.
- **Retire an active webhook.** Pause rather than delete, so it can be turned back on. Card title `Stop sending <event> to <site>`. After Approve: `fluid_api("/api/company/webhooks/<id>", "PUT", { "webhook": { "active": false } })`.
- **Delete inactive webhooks**, only those the user chose: card title `Delete <n> inactive webhooks`, listing each site and event. After Approve: `fluid_api("/api/company/webhooks/<id>", "DELETE")` for each.
- **Agent access decisions.** Card title `Approve <requester>'s access` or `Deny <requester>'s access`. After Approve: `fluid_api("/api/v2025-06/agent_access_requests/<id>/approve", "POST")` or `/deny`. If Fluid refuses, tell the user to decide it themselves in the admin.

After each write, read the list again (keys, clients, public keys or webhooks) and confirm the change in one line. If Fluid refuses a change, tell the user its reason in plain words and move on.

## 6. Save the review record

Write `key-reviews/{{today}}.md` with `write_file`:

- Date, company, and who ran the review ({{user.name}}, {{user.email}}).
- Every key, client and public key at the start: label, created and expiry dates, what it can do in plain words, last seen (or "can't tell"), flags, decision and reason. No token values.
- Every active webhook: site, event, owning app, signed or not, flags, decision and reason.
- The destination sites the user recognized, so the next review only asks about new ones.
- Agent access requests and decisions.
- Every change made, with the time it was read back as done.
- For the developer: rotations to do (unsigned webhooks, app clients with old secrets), keys to give a narrower role, with who owns each.
- Open items left as "fix later", with who owns them.
- The next review date: three months out.

Show the user the path to the record and the three most important things that changed. If nothing was flagged and nothing changed, say so in one line and still save the record: auditors need proof the review happened.
