# Amazon Product Analysis

An interactive catalog analysis built with **SQL, Excel and Tableau**. It asks which products attract the most reviews and which categories offer the deepest discounts. The dataset contains 1,440 fictional Amazon-style listings across 12 categories. The product names, prices and review counts are generated for this demonstration.

![Excel dashboard showing catalog metrics and product counts by discount band](docs/preview.png)

## Explore the project

| Open | What to try |
| --- | --- |
| [Browser dashboard](docs/index.html) | Download and open locally. Choose **Office** to see its most-reviewed products and its largest discounts. |
| [Excel workbook](dashboards/Overview.xlsx) | Change the category in **Dashboard!B5**. The KPIs and discount-band chart recalculate. Each product is available on the Records sheet. |
| [Packaged Tableau workbook](dashboards/Analysis.twbx) | Open in Tableau Desktop and select the **Amazon product analysis** dashboard tab. Each chart has a separate category control so you can compare selections. |
| [SQL analysis](sql/02_analysis.sql) | Read 12 named queries, including category joins, within-category rankings and a top-10 review leaderboard. The [results](results/) folder contains their outputs. |

## Findings from the sample

| Question | Result |
| --- | --- |
| Which product leads on reviews? | Desk organizer · Model 017 (P00200) has 5,131 recorded reviews. |
| Which category leads on mean discount? | Electronics at 34.13%, compared with 24.28% across the catalog. The generator assigns an extra discount to electronics. |
| What does a typical listing cost on average? | The mean sale price is ₹1,024.83. Each listing contributes once. |

Review count measures visible engagement. Sales volume and review text are unavailable in this sample.

## From raw listings to results

1. [Generate source rows](scripts/sample.py) with a fixed seed. The 1,476 rows include duplicate listings, category casing differences, rupee symbols, separators and missing metrics.
2. [Clean in SQLite](sql/01_clean.sql). Normalize category names, parse prices, preserve unknown ratings and review counts as NULL, deduplicate rows, and join products to the category table. Product IDs must be unique after cleaning.
3. Derive each discount as `1 − sale_price / list_price`. Average these per-product fractions within each group. Exclude missing counts from the review ranking and break ties using product ID.
4. Export a [clean catalog](data/clean.csv) and query results. The charts and workbooks use the same catalog.

## Reproduce locally

From this repository folder with Python 3.10 or later, run the following. The SQL and browser preview steps use the Python standard library.

```sh
python scripts/analyze.py
python scripts/build_preview.py
python scripts/build_tableau.py
python -m pip install -r requirements.txt
python scripts/build_excel.py
```

Open `docs/index.html` directly in a browser. For a hosted preview, publish the `docs` folder using GitHub Pages. Rebuilding creates `data/analysis.sqlite` with raw stage rows, cleaned tables and the catalog view. The downloaded dashboards already include their data.

## Field guide

| Field | Meaning |
| --- | --- |
| product_id, product_name | Stable listing identifier and fictional display name |
| category | One of 12 standardized categories |
| list_price, sale_price | Original and discounted prices in INR |
| discount | Fraction of list price saved |
| rating | Average listing rating on a 1–5 scale, when known |
| review_count | Recorded count of customer reviews, when known |
