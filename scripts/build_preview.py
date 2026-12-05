"""Build the self-contained GitHub Pages preview from the SQLite analysis."""
import json
import sqlite3
from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parents[1]
TITLE = "Product pricing and reviews"
SCOPE = "Amazon product analysis"
FILTER = "Category"
DETAIL = "How do prices, discounts and review activity vary across the catalog?"
FOOTER = "Prices in INR. Averages weight each product equally. Missing review counts and ratings are excluded from their respective metrics."


def snapshot(db, choice):
    where, p = ("", ()) if choice == "All" else (" WHERE category = ?", (choice,))
    source = " FROM catalog" + where
    n, price, discount, rating = db.execute("SELECT count(*), avg(sale_price), avg(discount), avg(rating)" + source, p).fetchone()
    if choice == "All":
        chart = db.execute("SELECT category, 100*avg(discount)" + source + " GROUP BY category ORDER BY 2 DESC",p)
        chart_title = "Average discount by category"
    else:
        chart = db.execute("SELECT product_name, 100*discount" + source + " ORDER BY discount DESC, product_id LIMIT 8",p)
        chart_title = "Largest product discounts"
    table = db.execute("SELECT product_name, category, review_count FROM (SELECT *" + source +
                       ") WHERE review_count IS NOT NULL ORDER BY review_count DESC, product_id LIMIT 10",p)
    return {"kpis":[["Products",f"{n:,}"],["Avg. sale price",f"₹{price:,.0f}"],["Mean discount",f"{discount:.1%}"],["Mean rating",f"{rating:.2f} / 5"]],
            "chart_title":chart_title,"chart":[[k,v,f"{v:.1f}%"] for k,v in chart],
            "table_title":"Top 10 by review count","headers":["Product","Category","Reviews"],
            "rows":[[name,category,f"{reviews:,}"] for name,category,reviews in table]}


OPTIONS = "SELECT DISTINCT category FROM catalog ORDER BY 1"


def main():
    database = ROOT / "data/analysis.sqlite"
    if not database.exists():
        raise SystemExit("Run python scripts/analyze.py first.")
    with sqlite3.connect(database) as db:
        choices = ["All"] + [row[0] for row in db.execute(OPTIONS)]
        snapshots = {choice:snapshot(db, choice) for choice in choices}
    page = (ROOT/"scripts/preview.html").read_text(encoding="utf-8")
    for key,value in {"title":TITLE, "scope":SCOPE, "filter":FILTER, "detail":DETAIL, "footer":FOOTER}.items():
        page = page.replace("{{"+key+"}}", escape(value))
    page = page.replace("{{data}}", json.dumps(snapshots, ensure_ascii=False).replace("<","\\u003c"))
    (ROOT/"docs/index.html").write_text(page,encoding="utf-8")


if __name__ == "__main__":
    main()
