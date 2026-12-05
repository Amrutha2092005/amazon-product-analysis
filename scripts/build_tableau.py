"""Build a portable Tableau workbook with an embedded CSV and per-view filters."""
import csv
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
TITLE = "Amazon product analysis"
FILTER = "category"
SHEETS = [
    ("Average sale price (INR)", "category", "sale_price", "avg"),
    ("Average discount", "category", "discount", "avg"),
    ("Customer reviews", "category", "review_count", "sum"),
    ("Average customer rating", "category", "rating", "avg"),
]
INTEGERS = {"review_count"}
DECIMALS = {"list_price", "sale_price", "discount", "rating"}
PERCENT = {"discount"}


def child(parent, tag, **attributes):
    return ET.SubElement(parent, tag, {k: str(v) for k, v in attributes.items()})


def definition(parent, field):
    numeric = field in INTEGERS or field in DECIMALS
    dtype = "integer" if field in INTEGERS else "real" if field in DECIMALS else "string"
    extra = {"default-format":"p0.0%"} if field in PERCENT else {}
    return child(parent, "column", datatype=dtype, name=f"[{field}]", caption=field.replace("_"," ").title(),
                 role="measure" if numeric else "dimension", type="quantitative" if numeric else "nominal", **extra)


def instance(field, agg):
    return f"[{agg}:{field}:{'nk' if agg=='none' else 'qk'}]"


def build():
    csv_path = ROOT / "data/clean.csv"
    with csv_path.open(encoding="utf-8") as stream:
        fields = next(csv.reader(stream))
    ns = "http://www.tableausoftware.com/xml/user"
    ET.register_namespace("user", ns)
    root = ET.Element("workbook", {"original-version":"10.5", "version":"10.5",
                                   "source-platform":"win"})
    source = child(child(root,"datasources"), "datasource", name="records", caption="Clean records",
                   inline="true", version="10.5")
    conn = child(source, "connection", **{"class":"textscan","directory":"Data","filename":"clean.csv",
                                         "separator":",","charset":"UTF-8","header":"yes"})
    rel = child(conn,"relation",name="clean",table="[clean#csv]",type="table")
    cols = child(rel,"columns",header="yes",separator=",")
    for i, field in enumerate(fields):
        dtype = "integer" if field in INTEGERS else "real" if field in DECIMALS else "string"
        child(cols,"column",datatype=dtype,name=field,ordinal=i)
    for field in fields:
        definition(source, field)
    worksheets = child(root,"worksheets")
    for title, dimension, measure, agg in SHEETS:
        table = child(child(worksheets,"worksheet",name=title),"table")
        view = child(table,"view")
        child(child(view,"datasources"),"datasource",name="records",caption="Clean records")
        deps = child(view,"datasource-dependencies",datasource="records")
        pairs = list(dict.fromkeys([(dimension,"none"),(measure,agg),(FILTER,"none")]))
        for field in dict.fromkeys(field for field, _ in pairs):
            definition(deps, field)
        for field, aggregation in pairs:
            derivation = {"none":"None","avg":"Avg","cnt":"Count","sum":"Sum"}[aggregation]
            child(deps,"column-instance",column=f"[{field}]",derivation=derivation,
                  name=instance(field,aggregation),pivot="key",type="nominal" if aggregation=="none" else "quantitative")
        filter_ref = "[records]." + instance(FILTER,"none")
        filter_node = child(view,"filter",**{"class":"categorical","column":filter_ref})
        child(filter_node,"groupfilter",function="level-members",level=instance(FILTER,"none"),
              **{f"{{{ns}}}ui-enumeration":"all",f"{{{ns}}}ui-marker":"enumerate"})
        child(child(view,"slices"),"column").text = filter_ref
        child(view,"aggregation",value="true")
        child(table,"style")
        pane = child(child(table,"panes"),"pane",**{"selection-relaxation-option":"selection-relaxation-allow"})
        child(child(pane,"view"),"breakdown",value="auto")
        child(pane,"mark",**{"class":"Bar"})
        child(table,"rows").text = "[records]."+instance(dimension,"none")
        child(table,"cols").text = "[records]."+instance(measure,agg)
    board = child(child(root,"dashboards"),"dashboard",name=TITLE)
    child(board,"style")
    child(board,"size",**{"sizing-mode":"fixed","maxwidth":"1200","minwidth":"1200","maxheight":"800","minheight":"800"})
    zones = child(board,"zones")
    base = child(zones,"zone",id="1",type="layout-basic",x=0,y=0,w=100000,h=100000)
    for idx,(title,*_) in enumerate(SHEETS):
        x, y = idx%2*50000, idx//2*50000
        child(base,"zone",id=idx*2+2,name=title,x=x+800,y=y+6000,w=48400,h=43000)
        child(base,"zone",id=idx*2+3,name=title,type="filter",param=filter_ref,
              mode="compact",x=x+800,y=y+300,w=48400,h=5500)
    windows = child(root,"windows")
    window = child(windows,"window",name=TITLE,**{"class":"dashboard"})
    views = child(window,"viewpoints")
    for title,*_ in SHEETS:
        child(child(views,"viewpoint",name=title),"zoom",type="entire-view")
    ET.indent(root)
    with ZipFile(ROOT / "dashboards/Analysis.twbx","w",ZIP_DEFLATED) as out:
        out.writestr("Analysis.twb",ET.tostring(root,encoding="utf-8",xml_declaration=True))
        out.write(csv_path,"Data/clean.csv")


if __name__ == "__main__":
    build()
