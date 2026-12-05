"""Rebuild the Excel dashboard from the database produced by analyze.py."""
import sqlite3
from pathlib import Path

import xlsxwriter
from xlsxwriter.utility import xl_col_to_name

ROOT = Path(__file__).resolve().parents[1]
VIEW, ID, FILTER = "catalog", "product_id", "category"
TITLE, LABEL = "Product pricing and reviews", "Category"
MEASURES = [
    ("Products", "COUNT", "product_id", "#,##0"),
    ("Avg. sale price · INR", "AVERAGE", "sale_price", '"₹"#,##0.00'),
    ("Mean discount", "AVERAGE", "discount", "0.0%"),
    ("Known reviews", "SUM", "review_count", "#,##0"),
]
GROUP, GROUP_TITLE, PLOT_TITLE = "discount_band", "Discount band", "Product count by discount band"
SOURCE = """SELECT *, CASE WHEN discount<0.15 THEN 'Under 15%' WHEN discount<0.30
 THEN '15 to <30%' ELSE '30% or more' END AS discount_band FROM catalog ORDER BY product_id"""
GROUPS = ["Under 15%", "15 to <30%", "30% or more"]
NOTE = "Discount is measured against list price. Review totals exclude missing counts."


def build(db):
    book = xlsxwriter.Workbook(ROOT / "dashboards/Overview.xlsx", {"strings_to_urls": False})
    dashboard = book.add_worksheet("Dashboard")
    data = book.add_worksheet("Records")
    options = book.add_worksheet("Options")
    ink, teal, cream = "#183446", "#11786F", "#F2F7F5"

    def style(**kwargs):
        return book.add_format({"font_name": "Calibri", "font_color": ink, **kwargs})

    title = style(font_size=22, bold=True, bg_color=ink, font_color="white", valign="vcenter")
    heading = style(bold=True, bg_color=teal, font_color="white", valign="vcenter")
    choice = style(bold=True, bg_color="#DDF0E9", border=1, border_color=teal)
    note = style(italic=True, font_color="#425A63")
    dashboard.hide_gridlines(2)
    dashboard.set_column("A:H", 17)
    dashboard.set_row(0, 42)
    dashboard.merge_range("A1:H1", TITLE, title)
    dashboard.merge_range("A2:H2", "Synthetic portfolio dataset  /  interactive Excel dashboard", note)
    dashboard.write("A5", LABEL, heading)
    dashboard.write("B5", "All", choice)
    dashboard.merge_range("C5:H5", "Choose a value to update the totals and chart.", note)
    filters = ["All"] + [r[0] for r in db.execute(f"SELECT DISTINCT {FILTER} FROM {VIEW} ORDER BY 1")]
    for i, value in enumerate(filters):
        options.write(i, 0, value)
    book.define_name("FilterValues", f"=Options!$A$1:$A${len(filters)}")
    dashboard.data_validation("B5", {"validate": "list", "source": "=FilterValues"})
    options.hide()

    cursor = db.execute(SOURCE)
    fields = [c[0] for c in cursor.description]
    data.write_row(0, 0, fields, heading)
    for row_num, row in enumerate(cursor, 1):
        data.write_row(row_num, 0, row)
    data.autofilter(0, 0, row_num, len(fields)-1)
    data.freeze_panes(1, 2)
    pct = style(num_format="0.0%")
    for i, name in enumerate(fields):
        fmt = pct if name in ("discount","dti","interest_rate","revolving_utilization") else None
        width = 32 if name == "product_name" else max(18, len(name)+4)
        data.set_column(i, i, width, fmt)

    def span(field):
        col = xl_col_to_name(fields.index(field))
        return f"Records!${col}$2:${col}${row_num+1}"

    criterion = span(FILTER)
    for i, (label, op, field, mask) in enumerate(MEASURES):
        col = 2*i
        dashboard.merge_range(6, col, 6, col+1, label, heading)
        cell = style(num_format=mask, font_size=18, bold=True, bg_color=cream)
        dashboard.merge_range(7, col, 7, col+1, "", cell)
        target = span(field)
        if op == "COUNT":
            all_rows, subset = f"COUNTA({target})", f"COUNTIF({criterion},$B$5)"
        else:
            all_rows, subset = f"{op}({target})", f"{op}IF({criterion},$B$5,{target})"
        sql_op = "AVG" if op == "AVERAGE" else op
        value = db.execute(f"SELECT {sql_op}({field}) FROM {VIEW}").fetchone()[0]
        dashboard.write_formula(7, col, f'=IF($B$5="All",{all_rows},{subset})', cell, value)
    dashboard.set_row(7, 35)
    dashboard.write_row("A11", [GROUP_TITLE, "Loans" if ID=="loan_id" else "Products"], heading)
    totals = dict(db.execute(f"SELECT {GROUP}, count(*) FROM ({SOURCE}) GROUP BY {GROUP}"))
    counts = []
    for i, group in enumerate(GROUPS,12):
        counts.append(totals[group])
        dashboard.write(f"A{i}", group)
        group_range = span(GROUP)
        formula = f'=IF($B$5="All",COUNTIF({group_range},A{i}),COUNTIFS({group_range},A{i},{criterion},$B$5))'
        dashboard.write_formula(f"B{i}", formula, None, counts[-1])
    dashboard.merge_range("A30:H30", NOTE, note)
    chart = book.add_chart({"type":"bar"})
    chart.add_series({"categories":"=Dashboard!$A$12:$A$14", "values":"=Dashboard!$B$12:$B$14",
                      "categories_data":GROUPS,"values_data":counts, "fill":{"color":teal},
                      "border":{"none":True}, "data_labels":{"value":True,"position":"outside_end"}})
    chart.set_title({"name":PLOT_TITLE})
    chart.set_legend({"none":True})
    chart.set_x_axis({"min":0,"major_gridlines":{"visible":True,"line":{"color":"#E4ECEB"}}})
    chart.set_y_axis({"reverse":True})
    chart.set_size({"width":600, "height":305})
    dashboard.insert_chart("C11",chart)
    dashboard.print_area("A1:H32")
    dashboard.set_landscape()
    dashboard.fit_to_pages(1, 1)
    dashboard.center_horizontally()
    dashboard.set_margins(0.25, 0.25, 0.25, 0.25)
    dashboard.activate()
    book.close()


if __name__ == "__main__":
    database = ROOT / "data/analysis.sqlite"
    if not database.exists():
        raise SystemExit("Run python scripts/analyze.py first.")
    with sqlite3.connect(database) as connection:
        build(connection)
