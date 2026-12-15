---
name: Second order nudge
description: Find first-time buyers who are now due to reorder, time it to how long each product really lasts, keep only the people you may market to, and send one reorder reminder per product after you approve it.
icon: repeat
---

# Goal

In direct sales and social selling, a customer's second order decides whether they stay. Most customers who never reorder were simply never reminded at the moment they ran out. For {{company.name}}, as of {{today}}:

1. learn from customers who already reordered how many days usually pass between the first and second order, per product
2. find the one-time buyers who are now in that window and haven't ordered again
3. keep only the people who agreed to marketing email, aren't mid-refund, and didn't just hear from the company
4. draft one short reminder per product and send it only to the groups the user approves

Steps 1 to 4 below only read. Nothing is sent until the user approves a card in step 6.

# Rules

- **Read first, send only with approval.** Every send batch starts with one `human_in_the_loop` card, and you END YOUR TURN until the user clicks Approve. At most 3 cards per turn.
- **Reminders are marketing.** Send every one with `message_type: "marketing"`, so Fluid checks consent, quiet hours and the company's per-person limit. Never send one as transactional, and never pass `no_queue`.
- **No offer unless the user names one.** Don't invent a discount, code or deadline. Make no health or results claim.
- **Talk in plain words.** Name products and customers by first name in the chat. Don't show ids, paths or JSON.
- If a read is refused, say in plain words which part you couldn't check and carry on. If a send is refused because the user turned on *Ask before making changes*, propose the exact title it returns with `human_in_the_loop`, END YOUR TURN, then retry the same call with `approval_id`. Never retry a refused send another way.

# Steps

## 1. Check the company can send marketing email

1. `fluid_api("/api/company/v2026-10/messaging/send-rules", "GET")`. Note the quiet hours and the email caps per person per day and week.
2. `fluid_api("/api/v2025-06/company-email-settings", "GET")`. Find the `company_marketing_message` row. If `active` is false, say marketing email is switched off in Settings > Communications, offer to finish the read-only report, and skip step 6.
3. `fluid_api("/api/company/v2026-10/messages?message_type=marketing&status=refused&created_after={{thirty_days_ago}}T00:00:00Z&limit=25", "GET")`. If refusals with a setup code (`email_sender_not_configured`, `promotional_set_not_ready`, `promotional_mail_unavailable`, `postal_address_missing`) show up, say what is left to set up in plain words and point to the `marketing/message-delivery-health` skill. Still build the report.

## 2. Pull 180 days of orders

Page through `fluid_api("/api/v202506/orders?start_date=<180 days before {{today}}>&end_date={{today}}&page[limit]=100", "GET")`, following `meta.pagination.next_cursor` as `page[cursor]` until it is null. Stop at 40 pages (4,000 orders) and say so if you hit the cap.

Drop orders whose `order_status` is `cancelled`, whose `financial_status` is `refunded`, or that have `pending_refunds` or an `in_flight_refund_total` above zero. For each remaining order keep `id`, `order_number`, `created_at`, `amount_in_base`, `first_item.title`, `items_count`, `starts_subscription`, and from `customer`: `id`, `full_name`, `orders_count`, `active_subscriptions_count`. Skip orders with no customer.

## 3. Learn when each product is reordered

1. **Repeat buyers.** Take customers with `orders_count` of 2 or more whose earliest order in the window is at least 30 days old. For up to 60 of them, spread across the top products by `first_item.title`, call `fluid_api("/api/v202506/customers/<customer id>/orders?sort=created_at&page[limit]=2", "GET")`. Record the first order's first item and the days between the first and second order.
2. **Reorder window per product.** For each product with at least 8 repeat buyers, take the median gap as the **due day**. The window runs from 5 days before the due day to 45 days after it. After that, the customer is lapsed and a reminder is the wrong message.
3. **Too few repeat buyers.** For a product with fewer than 8, ask the user once in a `steps` panel how many days one unit usually lasts. If they don't know, use 30 days and say so in the report.

## 4. Build the due list

1. **One-time buyers.** Keep customers whose `orders_count` is 1, whose `active_subscriptions_count` is 0, and whose only order didn't start an autoship. Their product is `first_item.title`. When `items_count` is above 1, still group them by the first item, and say in the report that baskets were grouped by their first item.
2. **In the window.** Keep the ones whose days since their order fall inside that product's window from step 3.
3. **May we email them?** For each, up to 300 customers, ranked by order value, call `fluid_api("/api/company/v2026-10/customers/<customer id>/contact-methods", "GET")`. Keep the customer only when an `email` method has `consent_marketing` true and `usable` true. Count the rest as "no marketing consent" or "address not usable".
4. **Did they just hear from us?** For each kept customer, call `fluid_api("/api/company/v2026-10/messages?customer_id=<customer id>&exclude_channel=flow&message_type=marketing&created_after=<7 days before {{today}}>T00:00:00Z&limit=5", "GET")`. Drop anyone with a marketing message that wasn't refused in the last 7 days. Also drop anyone who already got a reminder from this skill: the same call with `query=running low` and no date limit.

## 5. Report

Open with one sentence: how many first-time buyers from the last 180 days have ordered again, how many are due now, and how many of those can be emailed.

Then one table per product, largest group first:

| Product | Due day | Due now | Can email | No consent | Already messaged | Value of their first orders |
|---|---|---|---|---|---|---|

Add the second-order rate (repeat buyers ÷ all customers whose first order is older than the due day) per product where there are at least 20 such customers. Say which number came from repeat buyers and which from the user's estimate or the 30-day default.

## 6. Draft and send what the user approves

1. **Ask once** in a `steps` panel: the link to use for each product (its product page, or the shop page), the reply-to address, and whether to include an offer. Use an offer only if the user names an active code, and check it's live with `fluid_api("/api/v2025-06/discounts?active=true", "GET")`.
2. **Draft one email per product.** Subject under 50 characters, always starting "Running low on <product>", so step 4 can find earlier reminders. Write 3 or 4 short sentences: when they bought it, that it's usually about time to reorder, one tip for getting the most from it, and the link. Plain text plus simple HTML, signed by {{company.name}}. No claims. Show every draft to the user.
3. **One card per product**, at most 3 per turn. Title: `Send reorder reminder for <product> to <n> customers`. The description holds the full email and the first 10 first names. END YOUR TURN.
4. **After Approve**, for each customer in that group: `fluid_api("/api/company/v2026-10/messages/email", "POST", { "customer_id": <customer id>, "message_type": "marketing", "subject": "<subject>", "text": "<text>", "html": "<html>", "reply_to": "<reply address>", "idempotency_key": "second-order-<customer id>-<order number>" })`. The key makes a repeat run safe.
5. **Read back.** Report how many Fluid accepted, how many are waiting out quiet hours, and how many were refused, with the reasons in plain words (no consent, frequency limit, setup). Don't retry a refusal.

## 7. Save the record

Write `second-order-nudge/{{today}}.md` with `write_file`. Include:

- the date, who ran it ({{user.name}}), and each product's due day and where it came from
- the counts from step 5
- each email sent and how many were accepted, queued or refused
- the date to measure results: the longest product window from today, plus 14 days

On that date, run this skill again or ask for orders since {{today}} from the customers you emailed. Compare their reorder rate with the customers who were due but had no consent. That group is a rough comparison, not a true holdout, so say so.

# What this report does not show

- A buyer who used a different email for their second order counts as a one-time buyer.
- Orders placed outside Fluid aren't seen.
- Delivered email is not a read email. Fluid records no opens or clicks, so judge the reminder by orders.
- Text reminders aren't sent. A US marketing text needs written consent for that number. Add them only when the user asks, through `/api/company/v2026-10/messages/sms` with `message_type: "marketing"`, after the same checks on the `phone` method.
