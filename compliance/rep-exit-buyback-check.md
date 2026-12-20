---
name: Rep exit buyback check
description: Check that every rep who left or asked to cancel got the refund or inventory buyback your policy and the law promise — work out what each one is owed from their own purchases in the buyback window, compare it with what was actually refunded, list who is short or overdue, and refund returned stock only with your approval.
icon: package-x
---

# Goal

Give {{company.name}}'s compliance and finance team a monthly answer to a question regulators and industry codes ask every direct-selling company: **when reps leave, do they actually get back what the company promised for the stock and kits they bought?**

A buyback promise only protects reps, and the company, if it is honored:

- The **DSA Code of Ethics** expects member companies to buy back currently marketable product, and sales kits a rep was required to buy, bought in the last **12 months**, at **at least 90%** of the rep's net cost, less fair set-offs.
- Several US states write the same rule into law for multilevel companies. Wyoming and Maryland, for example, require repurchase at no less than 90% of the participant's net cost when the participant cancels.
- The **FTC** says a buyback policy is part of telling real retail demand apart from inventory loading, but only if reps use it and it is honored.
- New reps in many countries also have a **cooling-off** right: they can cancel shortly after joining and get their kit and fees back in full.

This skill works out, rep by rep, what the company's own policy says each leaver is owed, checks it against the refunds already in Fluid, and lists who is short, overdue or never told. It is a check, not legal advice. Send questions about a specific rep, or about which law applies, to the company's counsel.

At the end the user has:

1. Every rep who left or asked to cancel in the window, with what the policy says they are owed and what was refunded.
2. A list of reps who are owed money, oldest first, with what to refund and why.
3. Refunds made only for returned stock the user approved, each one read back.
4. A dated record in the project that shows the team honors its buyback promise.

# Rules

- **Read first, refund only with approval.** Nothing changes in Fluid until the user approves a refund on a `human_in_the_loop` card. Never cancel an order, change a member or message a rep from this skill.
- **Product must be back first, unless the policy says otherwise.** A buyback refund is for stock the company received back, or for a kit the policy refunds without a return. Ask the user when unsure.
- **Same policy for everyone.** Apply the same terms to every leaver, top leader or brand-new rep. Write down every exception the user makes and why.
- **Facts, no judgement.** Say what the orders and refunds show. Whether someone is owed money under the law is the user's and counsel's call.
- **Talk in plain words.** Name reps, products, kits, countries and dates. Don't show ids, paths or JSON in the chat.
- If a read is refused, say in plain words which part you couldn't check and carry on with the rest.
- Keep working numbers in the project (`buybacks/work/`), not in the chat, when the list is long.

# Steps

## 1. Load the last run and confirm the policy

1. `list_dir` on `buybacks/` in the active project. If there is an earlier record, read the newest with `read_file` and keep: the policy terms used, reps already settled, refunds still open and their due dates, and exceptions with their reasons.
2. Read the company's setup:
   - `fluid_api("/api/v2025-06/member-types", "GET")`. Pick the member types that are reps, and confirm with the user if more than one could be.
   - `fluid_api("/api/settings/company_countries", "GET")` for the countries the company sells in.
   - `fluid_api("/api/agreements", "GET")`, then `fluid_api("/api/agreements/<id>", "GET")` for the rep agreement or policies in each country. Find and quote the buyback, cancellation and cooling-off terms.
   - `fluid_api("/api/enrollment_packs", "GET")` and `fluid_api("/api/enrollment_packs/<id>", "GET")` for the kits, so kit purchases can be recognised by product.
3. Show the user in one `steps` panel, prefilled from the agreements and the last run:
   - **Window:** reps who left or asked to cancel in the last full month (default), or another range.
   - **Buyback terms:** the share of net cost refunded (default 90%), how far back purchases count (default 12 months), whether required kits count (default yes), and how long the company has to pay after a request (default 30 days).
   - **Excluded products:** items the policy excludes, such as products past their shelf life, or items clearly labeled seasonal, discontinued or promotional before purchase.
   - **Cooling-off:** days a new rep has to cancel for a full refund, per country (default: what the agreement says; ask if it says nothing).
   - **Set-offs:** whether commissions already paid on returned purchases are deducted (the commission system knows those amounts, Fluid doesn't).
   - **Buyback requests:** any requests received by email or support that aren't in Fluid. The user pastes names or emails, with the date received.

## 2. Find the leavers

1. Page through `fluid_api("/api/v2025-06/members?filter[member_type_slug][]=<rep type>&filter[active]=false&filter[updated_at_from]=<window start>&page[limit]=100", "GET")` (repeat `filter[member_type_slug][]` for each rep type), following `meta.pagination.next_cursor` as `page[cursor]`. Keep each rep's name, country, join date, `legacy_user_company_id` and `legacy_customer_id`.
2. For each one, read `fluid_api("/api/v202506/user_company_change_logs?user_company_id=<legacy_user_company_id>", "GET")` and take the newest `rep_deactivated` entry as the leaving date. Keep reps whose leaving date is in the window; drop the rest (updated for another reason).
3. Add each pasted request: look the person up with `fluid_api("/api/v2025-06/members?filter[search]=<name or email>", "GET")`. A request from a rep who is still active counts too. Use the date received as the request date.
4. Add open items from the last record. Say how many leavers you found in each group.

## 3. Work out what each leaver is owed

For each leaver:

1. **Their own purchases in the buyback window:** `fluid_api("/api/v202506/members/<member id>/orders?status=all&sort=-created_at&page[limit]=100", "GET")`, following `next_cursor` until orders are older than the window before the leaving or request date. Keep completed orders only. For each order, read `fluid_api("/api/v202506/orders/<id>", "GET")` for its items (`id`, title, `sku`, `quantity`, `refundable_quantity`, `total`, `discount_amount`, `paid_amount`) and its `pending_refunds` and `in_flight_refund_total`.
2. **Net cost per item:** the item's `total` minus `discount_amount`. Leave out excluded products, and units already refunded (`quantity` minus `refundable_quantity`).
3. **Cooling-off:** if the rep left within their country's cooling-off days of joining, mark their kit order and enrollment fee as **owed in full**.
4. **Policy amount:** buyback share × net cost of the units still refundable, plus anything owed in full under cooling-off. Show the set-off separately when the user said commissions are deducted, as "less commissions paid, from the commission system".
5. **Already refunded:** for each order, the units and amounts refunded so far, and refunds still in flight. A refund the provider accepted but hasn't settled counts as in flight, not as paid.

Give each leaver a status:

| Status | When |
|---|---|
| **Settled** | Refunded at least the policy amount for what came back, or nothing was owed |
| **Owed, waiting for return** | Owes a buyback, but the stock isn't back yet |
| **Owed, overdue** | Stock back or request received, unpaid past the payment deadline |
| **Owed, short** | Refunded less than the policy amount |
| **Cooling-off owed** | Cancelled within cooling-off, kit or fee not fully refunded |
| **No request** | Left with refundable stock in the window but never asked. Note it only. Some laws and policies require telling leavers about the buyback, so ask the user whether they want a reminder drafted outside this skill |

## 4. Show the picture, then the list

1. **Picture:** leavers in the window, how many were owed anything, how much was owed and refunded in total, the median days from request to refund, and how many are overdue. Compare with the last record when there is one.
2. **The list:** Cooling-off owed and Owed, overdue first, oldest request first, then Owed, short, then Owed, waiting for return. For each rep: name, country, leaving or request date, what came back or is owed (products and units), the policy amount, refunded so far, the difference, and days waiting.
3. **Patterns:** one kit or product behind most claims, one country slower than the rest, or many recent joiners leaving with full kits. That is usually a kit, plan or onboarding problem. Say who should hear about it: whoever owns the plan, or the field success team.
4. **Volume taken back:** a refund reverses the volume those purchases earned. If any leaver's purchases counted toward a rank or bonus that was already paid, offer to run the `finance/commission-clawback-list` skill with `run_skill`, so the commission team handles it in the next run.

Ask the user, in a `steps` panel, what to do with each owed rep: **refund now**, **waiting for the return**, **exception** (with a reason) or **later**.

## 5. Refund what the user approves

For each rep marked **refund now**:

1. Confirm what came back: the units per order, and whether they go back to stock.
2. Gate it with `human_in_the_loop`. Title `Buyback refund for <rep name>`, suggestion_id `buyback-refund:<order id>:<{{today}}>`. Show the orders, products, units, policy share, amount and reason in plain words.
3. On approval:
   - **Returned items:** `fluid_api("/api/refunds/items", "POST", { "order_id": <id>, "reason": "Buyback on leaving: <policy share> of net cost", "order_items": [{ "id": <item id>, "quantity": <units>, "restock": <true if resalable> }], "cancel_order": false })`.
   - **Where the refund is a share of the price,** not the whole item: `fluid_api("/api/refunds", "POST", { "order_id": <id>, "type": "partial", "amount": <amount>, "reason": "Buyback on leaving: <policy share> of net cost" })`.
   - **Cooling-off kit or fee in full:** `fluid_api("/api/refunds", "POST", { "order_id": <id>, "type": "all", "reason": "Cancelled within cooling-off period" })`.
4. Read the order back with `fluid_api("/api/v202506/orders/<id>", "GET")`. A refund the provider accepted but hasn't settled shows in `pending_refunds`. Report it as **on its way**, not done. If a refund is refused, say why in plain words and leave the rep as owed.

Never refund more than the order has left to refund, and never refund an order the user didn't approve.

## 6. Save the record

Write `buybacks/{{today}}.md` with `write_file`:

- Date, company, who ran it ({{user.name}}, {{user.email}}), the window, and the policy terms as quoted from the agreements, per country.
- The picture from step 4.1.
- Every leaver with their status, policy amount, refunded amount, refunds made today and whether each has settled, and the user's decision with its reason.
- Exceptions the user made, and why.
- Open items with their due dates, and the date of the next run (default: the 5th of next month).

End with the path to the record, the number of reps still owed with the total, and the oldest open request.
