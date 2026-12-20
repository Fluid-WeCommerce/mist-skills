---
name: Chargeback evidence pack
description: Build the evidence for one card dispute from Fluid — the order, the card's history with you, accepted terms, delivery, autoship and refund records — matched to the dispute reason, then draft the response and say plainly whether it's worth fighting.
icon: file-check
---

# Goal

Put together everything {{company.name}} needs to answer one card dispute (chargeback) before the deadline, from what Fluid already holds, and draft the response for the payment provider's dispute portal. Disputes come with a short deadline, often 7 to 20 days, and the evidence is spread across the order, the customer's history, the terms they accepted, shipping and autoship. Most merchants lose disputes because they answer late or send evidence that doesn't match the reason. This skill gathers the right evidence for the reason, writes it up, and says when the dispute isn't worth fighting.

The dispute itself lives in the payment provider's portal. Fluid holds the order-side evidence. The user files the response there.

# Rules

- **Read only.** This skill changes nothing in Fluid. It doesn't refund, cancel, edit or message anyone.
- **Never refund a disputed charge.** The bank has already taken the money back. A refund on top pays it twice. If the user wants to give up, they **accept** the dispute in the provider's portal instead.
- **Evidence must match the reason.** Proof of delivery doesn't answer a fraud claim, and a fraud defense doesn't answer "I cancelled". Send only what answers the reason given.
- **Facts only.** Write what the records show, with dates. Don't call the cardholder a liar or guess at their intent.
- **Keep personal data to what the dispute needs.** The pack goes only to the payment provider. Show at most the card's last four digits. Never include full card numbers, other customers' details or internal notes that aren't about this order.
- **Talk in plain words in chat.** Name the order by number, amounts with currency, cards as "Visa ending 4242". No ids, paths or JSON in chat. The evidence file can quote order numbers and dates.

# Steps

## 1. What's being disputed

Ask the user, in one message, for what the provider's dispute notice shows. Skip anything they already gave:

1. The order number, or failing that the charge date, amount and card's last four digits
2. The reason (the provider's wording or the network code, for example Visa 10.4, 13.1, 13.2, 13.3, 13.6, 13.7, 12.6, or Mastercard 4837, 4853, 4841, 4834)
3. The response deadline
4. Whether it's an inquiry or early warning (no money taken yet) or a chargeback (money already taken)

Sort the reason into one bucket:

| Bucket | Typical codes | What wins |
|---|---|---|
| **Fraud: "I didn't make this"** | Visa 10.x, Mastercard 4837/4863, "fraudulent" | Earlier undisputed orders on the same card and account, same shipping address, the account's own login and history |
| **Not received** | Visa 13.1, Mastercard 4855, "product not received" | Shipping to the cardholder's address, carrier and tracking, delivery confirmation |
| **Cancelled autoship** | Visa 13.2, Mastercard 4841, "subscription canceled" | Accepted autoship terms, the charge came before any cancellation, earlier renewals that weren't disputed |
| **Not as described or returned** | Visa 13.3, 13.7, Mastercard 4853, "product unacceptable" | The product page and terms accepted, the refund policy, whether a return ever arrived |
| **Refund not given** | Visa 13.6, Mastercard 4860, "credit not processed" | The refund already paid, with date and amount, or the policy that didn't allow one |
| **Charged twice** | Visa 12.6, Mastercard 4834, "duplicate" | Each charge is its own order, with different items or dates |

If the reason doesn't fit a bucket, say so and gather the general pack (steps 2 and 3, plus the terms).

## 2. Find the order and the charge

1. With an order number: `fluid_api("/api/v202506/orders?order_number=<number>", "GET")`. Without one: `fluid_api("/api/v202506/orders?start_date=<charge date minus 2 days>&end_date=<charge date plus 2 days>&search=<customer email or name if known>&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]`. Then match on total and the card's last four in step 2.2. If more than one order matches, list them and ask which.
2. `fluid_api("/api/v202506/orders/<id>", "GET")`. Keep: order number, `created_at`, totals and currency, `order_items` (titles, quantities, prices), `bill_to`/`billing_address` and `ship_to`/`shipping_address`, `email`, `customer`, `rep`, `payments[]` (`card_network`, `last_four`, `first_six_digits`, amount, status), `refunds`, `subscription`/`subscriptions`, `fulfillment_status`, `discount_codes` and `agreement_acceptances`.
3. Confirm the disputed amount matches a payment on this order. If it doesn't, stop and tell the user. Answering with the wrong order loses the dispute.
4. **Already refunded?** If `refunds` show a refund paid before the dispute date, that's the answer for every bucket: the cardholder already has their money. Make it the first exhibit and skip to step 4.

## 3. Gather the evidence for the bucket

Gather the bucket's evidence first, then the general items that help every bucket.

**Fraud**
1. `fluid_api("/api/v202506/customers/<customer id>/orders", "GET")`, paged. Keep earlier orders that are completed, not refunded, and paid with the same `last_four` and `first_six_digits`. Mark those placed **120 to 365 days** before the disputed charge. Visa's Compelling Evidence 3.0 can clear a fraud dispute with two such undisputed transactions plus matching details, and Fluid can show the matching shipping address and customer account. Say which earlier orders qualify by date. The provider decides eligibility, and Fluid has no device or IP data to add.
2. Same shipping address on earlier orders, how long the customer account has existed (`GET /api/customers/<customer id>`), and any orders delivered to that address that weren't disputed.
3. `fluid_api("/api/orders/<id>/fraud_check_details", "GET")` for the screening result at checkout. Include it only if it approved the order.

**Not received**
1. `fluid_api("/api/order_fulfillments?order_id=<id>", "GET")` for when each part shipped and which items.
2. `fluid_api("/api/tracking_informations?order_id=<id>", "GET")` for carrier, tracking number and `tracking_url`. Open the tracking page with `web_fetch`. If it shows a delivery date and city, quote them with the date you checked. If the page doesn't load, ask the user for the carrier's proof of delivery.
3. Check that the shipping address matches the billing address, or explain the difference (a gift, a rep's address).
4. If nothing shipped, say this dispute is likely lost and recommend accepting it.

**Cancelled autoship**
1. The order's `subscription`, then `fluid_api("/api/subscriptions/<token>", "GET")` for its status, plan, start date, billing interval and any cancellation date it shows.
2. `fluid_api("/api/v202506/orders?subscription_id=<id>&page[limit]=100", "GET")` for earlier renewals. List them with dates, and mark any that were refunded.
3. `agreement_acceptances` on the first order of the subscription (and this one): title, `accepted_at`, `acceptance_context`, `acceptance_method`, and the subscription or refund terms text from `content_snapshot`. Quote the lines about renewing and how to cancel.
4. `fluid_api("/api/customer_notes?customer_id=<customer id>&per_page=100", "GET")`. Look for any cancellation request **before** the charge date. If one exists, the dispute is likely lost: say so and recommend accepting it.

**Not as described or returned**
1. The product page as sold: `fluid_api("/api/v202604/company/products/<product id>", "GET")` for title, description and images, noting they show the page today, not on the order date.
2. The refund or return policy the customer accepted, from `agreement_acceptances` (`content_snapshot`), or the store's policy page.
3. `refunds` on the order and `customer_notes` for any return request, its date, and whether anything came back.

**Refund not given**
1. Every refund on the order with amount, date and status (`GET /api/company/refunds/<refund id>` for each).
2. If no refund was owed, the accepted refund policy text and the dates that put the request outside it.

**Charged twice**
1. Every order on this card within 7 days of the charge. Show that each has its own items, totals and order number.

**General (every bucket)**
- Customer name, email and how long they've been a customer, and the number of earlier orders they didn't dispute.
- The rep the order credits, if any. A rep who knows the customer can sometimes confirm the purchase. Note it for the user, but don't put the rep's details in the pack.
- `customer_notes` about this order.

## 4. Judge it and write the pack

1. **Recommendation**, one of:
   - **Fight:** the bucket's key evidence is there.
   - **Fight, weak:** some evidence, missing the key piece. Say what's missing and what the user could add from outside Fluid (carrier proof of delivery, emails with the customer, a renewal reminder email).
   - **Accept:** a refund was already owed, nothing shipped, a cancellation came before the charge, or the amount is smaller than the effort. Name the reason.
2. Write the file with `write_file` to `chargebacks/<order number>-<{{today}}>.md`:
   - A summary table: order number, charge date, amount and currency, card ("Visa ending 4242"), reason and bucket, deadline, recommendation.
   - **Response letter** (under 300 words, factual, addressed to the issuing bank): what was bought and when, the reason the charge is valid, and a numbered list of exhibits.
   - **Exhibits**, numbered to match the letter, each with its source and date: order details, delivery, prior orders, accepted terms (quoted), refunds, notes.
   - **What's missing** and where the user can get it.
3. In chat: the recommendation in one line, the 3 strongest pieces of evidence, anything missing, the deadline with how many days are left, and the file path. Remind the user to upload the response in the payment provider's dispute portal before the deadline. This skill doesn't submit it.
4. If the user has several disputes, offer to run this again for the next one, soonest deadline first.
