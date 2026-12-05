---
name: AI assistant traffic
description: Show how many visitors ChatGPT, Perplexity, Claude, Gemini, Copilot and other AI assistants sent to the store, whether they bought, how they compare with Google and every other source, and which AI hosts the report cannot see.
icon: message-square-text
---

# Goal

Shoppers now ask an AI assistant what to buy and click a link to a store. Adobe reports that these visits convert better than other traffic, but Fluid's channel split files every AI assistant under the catch-all **referral** channel, so the merchant never sees them as a group. Fluid does record the referring site on each visit, and the traffic sources report returns orders, revenue and conversion rate per referring site. This skill reads that report, pulls out the AI assistants, and tells {{company.name}} how much they send, how well it converts, and what to do about it.

This is clicks from an assistant to the store. It is not orders an agent placed itself: those are in **Agent orders report**. Do not mix the two, and do not quote outside benchmarks as if they described this store. The skill only reads data. It changes nothing in Fluid. Today is {{today}}.

# Steps

1. **Read the sources report twice.** `fluid_api("/api/analytics/traffic/sources?period=last_30_days", "GET")` and `fluid_api("/api/analytics/traffic/sources?period=last_90_days", "GET")`. Both need the caller to be an admin or rep with dashboard access; if either returns 403, stop and say who needs to run it. If `total_visitors` is under 500 for the 30-day window, say the store is too small for a reliable read and still show the numbers.
2. **Find the AI assistants in `referrers`.** Each row has `host`, `name`, `visitors`, `page_views`, `orders`, `revenue` and `conversion_rate`. Count a row as an AI assistant when its `host` or `name` matches one of: `chatgpt.com`, `chat.openai.com`, `perplexity.ai`, `claude.ai`, `gemini.google.com`, `copilot.microsoft.com`, `you.com`, `poe.com`, `character.ai`, `meta.ai`. Match on the host ending, so `www.perplexity.ai` counts. Do not count `google.com` or `bing.com`: those are search, even when an AI answer sits on top of them. If the user names another AI host, add it and say you did.
3. **Add them up.** Total the AI rows for each window: visitors, page views, orders, revenue, and conversion rate (orders divided by visitors, computed here from the totals, not averaged from the rows). List each assistant separately: name, visitors, orders, revenue, conversion rate. Leave out a conversion rate when an assistant has fewer than 100 visitors and write "too few to compare".
4. **Compare with the rest.** From `channels`, take the store's overall conversion rate (total orders divided by `total_visitors`) and the conversion rate of `organic` and `social`. Say whether the AI total is above, below, or about the same as each, and by how much. Do not call a gap meaningful when the AI group has fewer than 20 orders; say it is too early.
5. **Check the trend.** Compare AI visitors in the 30-day window with the other 60 days of the 90-day window (90-day total minus 30-day total, divided by two, for a rough per-30-day figure). Say rising, flat or falling. If the 90-day report has no AI rows at all, say no AI assistant has sent measurable traffic in 90 days.
6. **Say what the report cannot see.** Always include these limits:
   - Only the top referring sites are listed; the tail is folded into one `(other)` row. An AI host with little traffic may sit inside `(other)`. Give that row's visitors so the user can see the most that could be hidden.
   - A shopper who copies a link out of an assistant, or an app that sends no referrer, arrives as **direct**. AI traffic is therefore a floor, not a total.
   - Fluid stamps the referring site on visits from the day that tracking began and does not backfill, so a long window may cover fewer days than it names. Use the period start dates in the response.
   - This does not say what the assistant said about the store or which product it showed.
7. **Output** these headings, in this order:
   - **Verdict** - one sentence: in the last 30 days AI assistants sent N visitors (X% of all visitors) and M orders worth R, converting at C% against the store's S%.
   - **By assistant** - a table: assistant, visitors, orders, revenue, conversion rate, for the 30-day window, with the 90-day visitors in a last column.
   - **Compared with other sources** - AI total, organic, social and the store overall, side by side.
   - **What to do** - at most three actions chosen from what the numbers show, each naming the existing skill that does it: when AI visitors are above zero but convert below the store, run **Brand Agent Brief** and **ChatGPT Readiness Fixes** so the answers an assistant gives match the product pages; when AI traffic is near zero, run **Agent Door Check** to confirm assistants can read the store at all; when orders placed by agents are the question, run **Agent Orders Report**. If nothing stands out, say so and suggest re-running monthly.
   - **Not seen** - the limits from step 6 that apply to this store.
   Write nothing to Fluid.

# What this skill does not do

It does not change the channel split, tag visits, or write any setting. It does not count orders that an agent placed itself. It does not tell the merchant which assistant to optimize for, because the numbers here are clicks from the assistant, and a small store's totals move with a handful of orders.
