---
name: Payment backup check
description: Check, country by country, that checkout, autoship renewals and staff orders can still take payment if the main payment provider fails, find backups that can't take renewals or have never handled a payment, and fix the backup order only where you approve.
icon: shield-check
---

# Goal

Find out, for every country {{company.name}} sells in, what happens on {{today}} if the payment provider that normally takes a card fails. When a provider errors or refuses a payment for a reason other than the card itself (a closed card or wrong number stops there), Fluid tries the next account in the company's backup order. That only helps if a backup exists for the country, is live, can take that kind of payment and has actually worked recently. Most companies find out during an outage that it doesn't: there is no backup for Canada, renewals have no backup at all, or the backup is still a sandbox account. In direct sales an outage costs more than one day's checkouts, because autoship renewals and new enrollments that fail are often never recovered. This skill maps the backup chain per country and payment type, checks each link's health, and fixes the order only with approval.

# Rules

- **Read first, write only with approval.** The only write is the backup order, one change per `human_in_the_loop` card. Never add, remove, activate or re-credential a payment account, and never change routing rules or test mode here: list those for the user to change in Payments settings.
- **Save the order before you change it.** Record the full current order for the affected payment type before any write, and give it back in the final report so the change can be undone.
- **Three payment types, three chains.** Checkout is a customer paying on the site (`cit`), renewals are autoship charges Fluid starts with a saved card (`mit`), staff orders are payments your team keys in (`moto`). A backup that can't take renewals doesn't protect autoship.
- **Talk in plain words.** Name providers by their account name and countries by name. No ids, paths, adapter names or JSON in the chat.

# Steps

## 1. Where you sell and what's set up

1. `fluid_api("/api/settings/company_countries", "GET")` for the countries the company sells in.
2. `fluid_api("/api/v2026-10/me?include=company,legacy_ids", "GET")` and keep `company.legacy_id`.
3. `fluid_api("/api/companies/<legacy_id>/payments_status/availability_by_country", "GET")`. For each country keep `status` (`ready`, `in_progress`, `not_configured`), each integration's `payment_account_name`, `integration_class`, `signal` (`green` live, `blue` test or sandbox, `gray` inactive) and `onboarding_status`, plus `vault_status` and `3ds.status` / `3ds.required`.

## 2. How payments are routed

1. `fluid_api("/api/fluid_orchestration/status", "GET")`. Keep:
   - `active_configuration` (`name`, `configuration_type`, `settings`): `rules` (each with `priority`, `payment_account_id`, `conditions`) for a rule-based set, or `distributions` (account and percentage) for a volume split. No active configuration means every payment starts at the top of the backup order.
   - `buckets_enabled`, and `default_fallback`: `priority_order` (each entry's account, `priority`, `active`, `bucket`). With bucket routing on, read each bucket's order; with it off, the one order serves every payment type.
   - `available_payment_accounts`: `name`, `active`, `sandbox`, `test`, `supports_cit`, `supports_mit`, `supports_moto`, `apple_pay_enabled`, `google_pay_enabled` and `countries` (country codes).
   - `test_mode`: `enabled` and each country's `resolvable`.
   - `payment_method_families` (for bank payments, if any) — report them alongside cards.
2. If the status call is refused, fall back to `fluid_api("/api/fluid_orchestration/default_fallback", "GET")` and `fluid_api("/api/payment_accounts?per_page=100", "GET")`, and say routing rules couldn't be read.

## 3. Build each country's chain

For each country and each payment type (checkout, renewals, staff orders):

1. **First choice:** the highest-priority rule whose `conditions.country_iso` includes the country and whose other conditions are empty or broad; with a volume split, every account in it that serves the country. If no rule matches, the first usable account in the backup order. Rules that also test amount, card network, bank or cart source apply only to some payments: list them under the country as "special cases".
2. **Backups:** the remaining accounts in the backup order for that payment type, in order, that are usable for the country.
3. An account is **usable** for a country and payment type only when it is `active`, not `sandbox` or `test`, lists the country in `countries`, and has `supports_cit` / `supports_mit` / `supports_moto` true for that type.
4. Keep the accounts in the chain that are **not** usable and why (inactive, test, doesn't serve the country, can't take that payment type), because they look like backups on the settings page but will never take a payment.

## 4. Has each link actually worked?

1. `fluid_api("/api/v202506/company/payments/payment-account-approval-rates?period=last_30_days", "GET")`. An account missing from the list handled no payments in 30 days.
2. `fluid_api("/api/v202506/payments/company_reports/average_latency_by_provider?period=last_30_days&interval=daily&filters[type]=live", "GET")`. It is split by provider type, so match it to accounts by their provider.
3. For each account that appears in any chain and took payments, `fluid_api("/api/v202604/analytics/payments/overview?mode=live&payment_account_id=<id>&from=<30 days before {{today}}>&to={{today}}", "GET")`: keep `summary.approval_rate`, the `days[]` with the most declines, and the `integration` row of `decline_reasons` (failures on the provider's or platform's side, not the shopper's card). If it answers 422, use a 14-day range.
4. For each account in a chain, note: approval rate, whether it took any payment in 30 days, days with a burst of provider-side failures, and whether it is much slower than the others.

## 5. Grade every country

Give each country one grade, using the worst finding:

- **Can't take payment:** availability status isn't `ready`; no usable first choice for checkout; or test mode is `enabled` and the country's `resolvable` is false (card payments there fail closed).
- **No backup:** a usable first choice but no usable backup for checkout or for renewals. Renewals with no backup put every autoship in that country on one provider.
- **Weak backup:** the only backup handled no payment in 30 days (never proven live), has a much lower approval rate, or errors often; or the card vault is `not_configured`, so saved cards may only charge through the provider that saved them.
- **Covered:** at least one usable, recently proven backup for checkout and renewals.

Also list, across all countries: accounts in a backup order that are inactive or test, routing rules pointing at an account that is inactive, test or doesn't serve the rule's countries, and countries where 3-D Secure is `required` but the vault isn't configured.

## 6. Report

Lead with one line: "<n> of <total> countries would keep taking payments if their main provider failed; <m> have no backup for renewals." Then:

1. **Fix first:** countries graded Can't take payment, each with the one thing to do.
2. **Country table:** country, grade, first choice, checkout backup, renewal backup, staff-order backup, wallets on (Apple Pay, Google Pay), and the 30-day approval of each named account.
3. **Backups that aren't really backups:** accounts listed in the order that will never take a payment, and why.
4. **Special-case rules:** rules that apply only to some payments in a country, in plain words.
5. **Suggested backup order:** for each payment type with a gap, the order you'd set using only accounts that are already usable — proven accounts before unproven ones, the higher approval rate first when two are alike. If no usable account exists for a country, say a second provider must be connected there in Payments settings, and that it should be able to take renewals.

If no country has a gap and every backup handled payments in the last 30 days, say so in two lines and stop.

## 7. Fix the backup order, with approval

Offer one change per payment type that has a gap and a usable fix:

1. Read the current order again (step 2). If it changed since the report, show the new order and stop.
2. Save the current order for that payment type in the chat as "Before: <account names in order>".
3. Propose it with `human_in_the_loop` (source `agent`, title `Set the <checkout | renewal | staff order> backup order`, a fresh `suggestion_id` of `payment-backup-order:<bucket>:<short random suffix>`), showing the before and after orders in account names and the countries it fixes. END YOUR TURN.
4. After approval:
   - With `buckets_enabled` true: `fluid_api("/api/fluid_orchestration/default_fallback", "PATCH", { "bucket": "<cit | mit | moto>", "order": [<payment account ids in the new order>] })`.
   - With it false, only the checkout order can be set: `fluid_api("/api/fluid_orchestration/default_fallback", "PATCH", { "bucket": "cit", "order": [<ids>] })`. If `default_fallback.stored_per_bucket` is true, don't write; tell the user to turn on bucket routing or edit the order in Payments settings.
5. Read `/api/fluid_orchestration/status` again and confirm the order matches. If it doesn't, say what it shows.

Finish with what changed (before and after), what the user must do by hand (connect a second provider, take a country out of test mode, fix a rule), and a suggestion to run this skill again after any provider change and once a quarter.
