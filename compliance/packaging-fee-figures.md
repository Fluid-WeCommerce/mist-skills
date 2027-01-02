---
name: Packaging fee figures
description: Work out how much packaging the company shipped into each US state and country in a reporting year, by material, from its own orders and the packaging recorded on each product, with a fill-in list for products still missing packaging, ready for the state packaging-fee (EPR) reports.
icon: recycle
---

# Goal

Give {{company.name}} the figures its packaging-fee reports ask for: how many kilograms of each packaging material it shipped into each US state and each country in one reporting year. Seven US states (Oregon, Colorado, California, Minnesota, Maryland, Washington and Maine) now charge brands for the packaging they ship in and ask for a yearly report by material, and the EU, UK and Canadian provinces have similar programs. A direct-sales or social-selling company ships almost every order to a home, so it is usually the "producer" these laws mean. The slow part of every report is the same: units shipped into each place times what each unit is packed in. This skill does that from Fluid's orders and leaves the filing, and the question of which laws apply, to the company and its adviser.

At the end the user has:

- A table of kilograms by material for each state and country, with the seven packaging-law states first.
- The share of units whose packaging was recorded, so they know how firm the figures are.
- `packaging-report/<year>-by-place.csv` with the same figures, and `packaging-report/<year>-missing-packaging.csv` listing the products still missing packaging, ranked by units shipped, for the operations team to fill in.

This skill reads only. It never changes a product, files a report or registers the company anywhere.

# Steps

1. **Pick the year and the places.** Ask the user which reporting year to count (default: last calendar year before {{today}}) and whether to include shipping boxes and fill. Tell them in one line that program dates and which laws apply to them change each year, and that their adviser or the program's own site has the final word; don't state whether they must file.

2. **Find the packaging for each product.** Packaging comes from one of two places; use the first that has data:
   - **Product custom fields.** Page through `fluid_api("/api/company/v1/products?per_page=50&page=<n>", "GET")` (`status[]=active` and `status[]=draft`; page from 1 until a page is empty) and open each with `fluid_api("/api/company/v1/products/<id>", "GET")`. For every variant, read `metafields` entries whose `namespace` is `packaging`: the `key` is the material (for example `pet`, `hdpe`, `pp`, `other_plastic`, `glass`, `paper`, `cardboard`, `aluminum`, `steel`) and the `value` is grams per unit. Map each variant `sku` to its grams by material. A SKU on two variants with different packaging is `ambiguous`; don't use it.
   - **A packaging file.** If no variant has `packaging` fields, ask whether the project has a packaging list and read it with `read_file` (columns `sku`, `material`, `grams`, one row per part). If neither exists, carry on: the whole year becomes the missing-packaging list in step 6.

   Never use a variant's `weight`: that is the product, not its packaging.

3. **Count units by place.** For each month of the year, export the shipping report, which has one row per order line: `fluid_api("/api/v202506/orders/export_csv?report_type=shipping&status=completed&start_date=<MM/01/YYYY>&end_date=<MM/last/YYYY>&async=false", "GET")`, then read the file at the returned `url` with `web_fetch`. If a month is empty, note it and move on. From each row keep only `ID`, `item_SKU`, `item_quantity`, `ship_to_state`, `ship_to_country` and `tracking_number`. Never copy names, emails, phones or street addresses into a file or the chat.
   - Add `item_quantity` to units per SKU per place. A place is the state for US orders (`ship_to_country` US) and the country for everything else.
   - Count shipments per place as distinct `tracking_number` values per order ID; an order with no tracking counts as one shipment.
   - Rows with no ship-to state or country go under `(no address)`; digital or pickup lines are in the export too, so say how many units that bucket holds.

4. **Ask about shipping packaging (if included).** Ask for the grams of each material in the usual shipment (box or mailer, fill, tape, packing slip), or per box size if they know which size goes with how many items. Use one figure per shipment unless they give sizes.

5. **Compute the figures.** For each place and material: units × grams per unit for every SKU with packaging, plus shipments × shipping grams, converted to kilograms and rounded to one decimal. Keep, per place, the units with packaging recorded and the units without.

6. **Show the result.**
   - One Markdown table: places as rows (Oregon, Colorado, California, Minnesota, Maryland, Washington, Maine first, then the other states by units, then countries), materials as columns, plus units, shipments and "packaging recorded" as a share of units.
   - Under it, the share of the year's units with packaging recorded across all places. Below 90%, say plainly that the figures are low by roughly the missing share and should not be filed as they are.
   - Write `packaging-report/<year>-by-place.csv` (place, material, kilograms, units, shipments, share recorded) and `packaging-report/<year>-missing-packaging.csv` (sku, product name, units shipped in the year, units shipped into the seven states, blank `material` and `grams` columns) with `write_file`, sorted by units, highest first. Name the ten SKUs that would close most of the gap.

7. **Close with one recommendation.** For example: "Fill in packaging for these 10 products first; they are 72% of your units in the seven states", or "Your figures cover 96% of units; send the Oregon and Colorado rows to whoever files for you, and check the due dates on the Circular Action Alliance site."

# Notes

- Figures are estimates built from recorded packaging, not weighed shipments. Say so under the table.
- A bundle or kit SKU counts with the packaging recorded on that SKU. If its parts ship in their own packaging, the bundle needs the total of its parts recorded on it.
- Refunds: completed orders that were later refunded still shipped, so they count. Cancelled orders aren't in a completed export.
- Each program defines "producer", de minimis thresholds and reporting materials its own way. This skill gives the quantities; it doesn't say who must report, what is owed or which categories a program uses.
- Don't add figures across currencies or mix units: everything here is kilograms, units and shipments.
