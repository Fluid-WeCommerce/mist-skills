---
name: Sale-week new buyer follow-up
description: After a big sale week, find the first-time buyers it brought in, compare them with returning buyers, and build a second-purchase plan and contact list.
icon: user-plus
---

# Goal

A sale week is the biggest acquisition week of the year, and orders often grow faster than revenue because discounts bring in people who never bought before. Those buyers are only worth what they spend next. For {{company.name}}, use orders to find the first-time buyers from the last 14 days, show how they differ from returning buyers, and turn them into a second-purchase plan. This skill only reads orders. It never sends a message, changes an order or changes a customer.

Today is {{today}}. The sale window is the 14 days ending today unless the user names other dates; ask once if the sale clearly ran on different dates.

# Steps

1. **Pull the window.** Page through `fluid_api("/api/v202604/orders?filter[start_date]=<window start>&filter[end_date]={{today}}&page[limit]=100", "GET")`, passing `meta.pagination.next_cursor` back as `page[cursor]` until it is null. This list has no total count, so count rows yourself. Stop at 20 pages (2,000 orders) and say so if you hit the cap; the report then covers the newest 2,000 orders only.
2. **Keep real buyer orders.** Drop orders whose `order_class` is `sample_order`, and orders with `order_status` of `cancelled` or `financial_status` of `refunded`. If `order_class` is missing on every order, this sign-in is not a company admin: say that class filtering was not possible and carry on. Keep `email`, `first_name`, `last_name`, `amount_in_base`, `currency_code`, `items_count`, `source`, `created_at`. Skip orders with no `email` and count them as "no email".
3. **Find who bought before.** Lowercase each distinct `email` in the window. For each, check for any earlier order: `fluid_api("/api/v202604/orders?search=<email>&filter[end_date]=<window start>&page[limit]=1", "GET")`. An order in the response means a returning buyer; none means a first-time buyer. Run at most 300 lookups; if there are more emails, check the 300 with the highest window spend and say the rest were not checked. If the search call returns 503, stop and tell the user the order search is unavailable, rather than guessing.
4. **Compare.** For first-time and returning buyers: buyers, orders, revenue and average order value in `amount_in_base`, average `items_count`, and the split by `source`. Leave out a figure when its group has fewer than 5 buyers and say "too few to compare". Do not mix currencies: totals use `amount_in_base` only.
5. **Check what the sale did to the mix.** Say what share of window orders came from first-time buyers, and whether their average order value is lower than returning buyers'. Do not compare against the previous period unless the user gives you its dates.
6. **Build the contact list.** List first-time buyers by window spend, highest first, with first name, email, order number, order date and spend. Show at most 25 in the report and offer the full list as a CSV file in the working folder. Say that sending to this list needs the buyer's consent for marketing, which the order does not prove, and that the merchant should filter it against their subscribed audience before use.
7. **Plan the second purchase.** In plain words give three steps, each tied to a number above: a welcome message timed to arrive after delivery; a replenishment or add-on reminder sized to the product's use-up time; a reason to come back that is not a deeper discount, for example early access or a bundle. If first-time buyers' average order value is more than 15% below returning buyers', say the sale discounted them into a smaller basket and point to the AOV lever audit skill.
8. **Report.** Open with one sentence: of N buyers in the window, how many were first-time and what share of revenue they brought. Then the comparison table, the source split, the contact list and the three-step plan. End with ONE next action, for example "export the list and run the welcome message through your messaging tool", or "too few first-time buyers to act on".

# What this report does not show

- A buyer who used a different email than before counts as first-time. Expect the first-time count to be somewhat high.
- Orders placed outside Fluid are not seen.
- Only 14 days of orders are read, so this says nothing about how long these buyers stay.
- The report gives no consent status. Check it before sending anything.
