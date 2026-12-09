"""Generate a ready-to-open Power BI Project (PBIP) for the Olist sales dashboard.

Output: dashboard/powerbi/pbip/
    Olist Sales Performance.pbip
    Olist Sales Performance.SemanticModel/   (TMDL model, measures, relationships)
    Olist Sales Performance.Report/          (one report page, PBIR-Legacy report.json)

The model loads the two pre-aggregated extracts (data/dashboard/*.csv) straight from
this repository on GitHub, so the project opens and refreshes with no local paths.
Change the DataUrl parameter (Transform data > Edit parameters) to point elsewhere.
"""
from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dashboard" / "powerbi" / "pbip"
NAME = "Olist Sales Performance"
DATA_URL = "https://raw.githubusercontent.com/bobyalqurthuby/sales-performance-analytics/main/data/dashboard/"
THEME_SRC = ROOT / "dashboard" / "powerbi" / "base_theme_CY23SU04.json"

NS = uuid.UUID("6f1c2a52-3c1e-4c55-9a38-0a7d1f0b5e11")


def tag(*parts: str) -> str:
    """Deterministic lineage tag, so re-running the script gives identical files."""
    return str(uuid.uuid5(NS, "/".join(parts)))


def hexid(*parts: str) -> str:
    return uuid.uuid5(NS, "v/" + "/".join(parts)).hex[:20]


# --------------------------------------------------------------------------- model
ORDERS_COLS = [  # name, tmdl type, M type, summarizeBy, format
    ("month", "dateTime", "type date", "none", "mmm yyyy"),
    ("customer_state", "string", "type text", "none", None),
    ("customer_region", "string", "type text", "none", None),
    ("payment_type", "string", "type text", "none", None),
    ("delivery_status", "string", "type text", "none", None),
    ("revenue", "double", "type number", "sum", "#,0.00"),
    ("freight", "double", "type number", "sum", "#,0.00"),
    ("orders", "int64", "Int64.Type", "sum", "#,0"),
    ("delivered_orders", "int64", "Int64.Type", "sum", "#,0"),
    ("late_orders", "int64", "Int64.Type", "sum", "#,0"),
    ("review_sum", "double", "type number", "sum", "#,0"),
    ("review_count", "int64", "Int64.Type", "sum", "#,0"),
    ("bad_reviews", "int64", "Int64.Type", "sum", "#,0"),
    ("repeat_orders", "int64", "Int64.Type", "sum", "#,0"),
]
CAT_COLS = [
    ("month", "dateTime", "type date", "none", "mmm yyyy"),
    ("product_category", "string", "type text", "none", None),
    ("customer_region", "string", "type text", "none", None),
    ("item_revenue", "double", "type number", "sum", "#,0.00"),
    ("items", "int64", "Int64.Type", "sum", "#,0"),
    ("orders", "int64", "Int64.Type", "sum", "#,0"),
]

ORDERS_MEASURES = [  # name, expression, format, description
    ("Total Revenue", "SUM ( Orders[revenue] )", "R$ #,0", "GMV: item price of revenue orders (excl. canceled/unavailable)."),
    ("Total Orders", "SUM ( Orders[orders] )", "#,0", "Number of revenue orders."),
    ("AOV", "DIVIDE ( [Total Revenue], [Total Orders] )", "R$ #,0.00", "Average order value."),
    ("Late Rate", "DIVIDE ( SUM ( Orders[late_orders] ), SUM ( Orders[delivered_orders] ) )", "0.0%",
     "Share of delivered orders that arrived after the estimated date."),
    ("Avg Review", "DIVIDE ( SUM ( Orders[review_sum] ), SUM ( Orders[review_count] ) )", "0.00", "Average review score (1-5)."),
    ("Bad Review Rate", "DIVIDE ( SUM ( Orders[bad_reviews] ), SUM ( Orders[review_count] ) )", "0.0%", "Share of reviews scored 1 or 2."),
    ("Repeat Order Rate", "DIVIDE ( SUM ( Orders[repeat_orders] ), [Total Orders] )", "0.0%",
     "Share of orders placed by a returning customer."),
    ("Revenue PY", "CALCULATE ( [Total Revenue], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )", "R$ #,0", "Revenue in the same period last year."),
    ("Revenue YoY %", "DIVIDE ( [Total Revenue] - [Revenue PY], [Revenue PY] )", "+0.0%;-0.0%;0.0%", "Year-over-year revenue growth."),
]
CAT_MEASURES = [
    ("Item Revenue", "SUM ( Categories[item_revenue] )", "R$ #,0", "Sum of item prices, by product category."),
    ("Items Sold", "SUM ( Categories[items] )", "#,0", "Order items sold."),
]


def m_source(file: str, cols) -> str:
    types = ",\n".join(f'\t\t\t\t\t        {{"{c}", {mt}}}' for c, _, mt, _, _ in cols)
    return (
        "\t\tsource =\n"
        "\t\t\t\tlet\n"
        f'\t\t\t\t    Source = Csv.Document(Web.Contents(DataUrl, [RelativePath = "{file}"]), '
        f"[Delimiter = \",\", Columns = {len(cols)}, Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),\n"
        "\t\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),\n"
        '\t\t\t\t    Typed = Table.TransformColumnTypes(Promoted, {\n'
        f"{types}\n"
        '\t\t\t\t    }, "en-US")\n'
        "\t\t\t\tin\n"
        "\t\t\t\t    Typed\n"
    )


def column_block(table: str, name: str, dtype: str, summ: str, fmt: str | None, hidden=False,
                 calculated=False) -> str:
    lines = [f"\tcolumn {name}", f"\t\tdataType: {dtype}"]
    if hidden:
        lines.append("\t\tisHidden")
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    lines += [f"\t\tlineageTag: {tag(table, 'col', name)}", f"\t\tsummarizeBy: {summ}"]
    if calculated:
        lines += ["\t\tisNameInferred", f"\t\tsourceColumn: [{name}]"]
    else:
        lines.append(f"\t\tsourceColumn: {name}")
    lines.append("")
    lines.append("\t\tannotation SummarizationSetBy = Automatic")
    if dtype == "dateTime":
        lines.append("")
        lines.append("\t\tannotation UnderlyingDateTimeDataType = Date")
    return "\n".join(lines) + "\n"


def measure_block(table: str, name: str, expr: str, fmt: str, desc: str) -> str:
    q = f"'{name}'" if any(ch in name for ch in " %") else name
    return (
        f"\t/// {desc}\n"
        f"\tmeasure {q} = {expr}\n"
        f"\t\tformatString: {fmt}\n"
        f"\t\tlineageTag: {tag(table, 'measure', name)}\n"
    )


def import_table(name: str, file: str, cols, measures, hidden_cols=()) -> str:
    out = [f"table {name}", f"\tlineageTag: {tag(name)}", ""]
    for mname, expr, fmt, desc in measures:
        out.append(measure_block(name, mname, expr, fmt, desc))
    for c, dt, _, summ, fmt in cols:
        out.append(column_block(name, c, dt, summ, fmt, hidden=c in hidden_cols))
    out.append(f"\tpartition {name} = m\n\t\tmode: import\n" + m_source(file, cols))
    out.append("\tannotation PBI_ResultType = Table\n")
    return "\n".join(out)


DATE_DAX = """\t\tsource = ```
\t\t\t\tVAR _days = CALENDAR ( DATE ( 2017, 1, 1 ), DATE ( 2018, 8, 31 ) )
\t\t\t\tRETURN
\t\t\t\t    ADDCOLUMNS (
\t\t\t\t        _days,
\t\t\t\t        "Year", YEAR ( [Date] ),
\t\t\t\t        "Quarter", "Q" & QUARTER ( [Date] ),
\t\t\t\t        "Month", FORMAT ( [Date], "mmm yyyy" ),
\t\t\t\t        "Month Start", DATE ( YEAR ( [Date] ), MONTH ( [Date] ), 1 ),
\t\t\t\t        "Year Month Num", YEAR ( [Date] ) * 100 + MONTH ( [Date] )
\t\t\t\t    )
\t\t\t\t```
"""


def date_table() -> str:
    cols = [
        ("Date", "dateTime", "none", "dd mmm yyyy"),
        ("Year", "int64", "none", "0"),
        ("Quarter", "string", "none", None),
        ("Month", "string", "none", None),
        ("'Month Start'", "dateTime", "none", "mmm yyyy"),
        ("'Year Month Num'", "int64", "none", "0"),
    ]
    out = ["table Date", f"\tlineageTag: {tag('Date')}", "\tdataCategory: Time", ""]
    for name, dt, summ, fmt in cols:
        raw = name.strip("'")
        lines = [f"\tcolumn {name}", f"\t\tdataType: {dt}"]
        if raw == "Date":
            lines.append("\t\tisKey")
        if raw == "Year Month Num":
            lines.append("\t\tisHidden")
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        lines += [f"\t\tlineageTag: {tag('Date', 'col', raw)}", f"\t\tsummarizeBy: {summ}",
                  "\t\tisNameInferred", f"\t\tsourceColumn: [{raw}]"]
        if raw == "Month":
            lines.append("\t\tsortByColumn: 'Year Month Num'")
        lines += ["", "\t\tannotation SummarizationSetBy = Automatic"]
        if dt == "dateTime":
            lines += ["", "\t\tannotation UnderlyingDateTimeDataType = Date"]
        out.append("\n".join(lines) + "\n")
    out.append("\tpartition Date = calculated\n\t\tmode: import\n" + DATE_DAX)
    out.append("\tannotation PBI_Id = " + uuid.uuid5(NS, "dateid").hex + "\n")
    return "\n".join(out)


def region_table() -> str:
    return (
        "table Region\n"
        f"\tlineageTag: {tag('Region')}\n\n"
        "\tcolumn Region\n"
        "\t\tdataType: string\n"
        f"\t\tlineageTag: {tag('Region', 'col', 'Region')}\n"
        "\t\tsummarizeBy: none\n"
        "\t\tisNameInferred\n"
        "\t\tsourceColumn: [Region]\n\n"
        "\t\tannotation SummarizationSetBy = Automatic\n\n"
        "\tpartition Region = calculated\n"
        "\t\tmode: import\n"
        "\t\tsource = ```\n"
        "\t\t\t\tDISTINCT (\n"
        "\t\t\t\t    UNION (\n"
        "\t\t\t\t        SELECTCOLUMNS ( Orders, \"Region\", Orders[customer_region] ),\n"
        "\t\t\t\t        SELECTCOLUMNS ( Categories, \"Region\", Categories[customer_region] )\n"
        "\t\t\t\t    )\n"
        "\t\t\t\t)\n"
        "\t\t\t\t```\n\n"
        "\tannotation PBI_Id = " + uuid.uuid5(NS, "regionid").hex + "\n"
    )


def write_model(base: Path) -> None:
    d = base / "definition"
    (d / "tables").mkdir(parents=True, exist_ok=True)
    (d / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1601\n\tcompatibilityMode: powerBI\n")
    (d / "model.tmdl").write_text(
        "model Model\n"
        "\tculture: en-US\n"
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
        "\tdiscourageImplicitMeasures\n"
        "\tsourceQueryCulture: en-US\n"
        "\tdataAccessOptions\n"
        "\t\tlegacyRedirects\n"
        "\t\treturnErrorValuesAsNull\n\n"
        "annotation __PBI_TimeIntelligenceEnabled = 0\n\n"
        'annotation PBI_QueryOrder = ["DataUrl","Orders","Categories"]\n\n'
        "ref table Orders\nref table Categories\nref table Date\nref table Region\n"
    )
    (d / "expressions.tmdl").write_text(
        f'expression DataUrl = "{DATA_URL}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
        f"\tlineageTag: {tag('DataUrl')}\n\n"
        "\tannotation PBI_ResultType = Text\n"
    )
    (d / "tables" / "Orders.tmdl").write_text(
        import_table("Orders", "orders_cube.csv", ORDERS_COLS, ORDERS_MEASURES,
                     hidden_cols={"month", "customer_region", "revenue", "freight", "orders", "delivered_orders",
                                  "late_orders", "review_sum", "review_count", "bad_reviews", "repeat_orders"}))
    (d / "tables" / "Categories.tmdl").write_text(
        import_table("Categories", "category_cube.csv", CAT_COLS, CAT_MEASURES,
                     hidden_cols={"month", "customer_region", "item_revenue", "items", "orders"}))
    (d / "tables" / "Date.tmdl").write_text(date_table())
    (d / "tables" / "Region.tmdl").write_text(region_table())
    rels = [
        ("Orders.month", "Date.Date"),
        ("Categories.month", "Date.Date"),
        ("Orders.customer_region", "Region.Region"),
        ("Categories.customer_region", "Region.Region"),
    ]
    (d / "relationships.tmdl").write_text("\n".join(
        f"relationship {tag('rel', f, t)}\n\tfromColumn: {f}\n\ttoColumn: {t}\n" for f, t in rels))
    (base / "definition.pbism").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.0", "settings": {}}, indent=2))
    (base / ".platform").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": NAME},
        "config": {"version": "2.0", "logicalId": tag("sm-logical")}}, indent=2))


# --------------------------------------------------------------------------- report
ALIAS = {"Orders": "o", "Categories": "c", "Date": "d", "Region": "r"}


def fld(kind: str, entity: str, prop: str) -> dict:
    return {"kind": kind, "entity": entity, "prop": prop, "ref": f"{entity}.{prop}"}


def select_item(f: dict) -> dict:
    key = "Measure" if f["kind"] == "m" else "Column"
    return {key: {"Expression": {"SourceRef": {"Source": ALIAS[f["entity"]]}}, "Property": f["prop"]},
            "Name": f["ref"], "NativeReferenceName": f["prop"]}


def expr_of(f: dict) -> dict:
    key = "Measure" if f["kind"] == "m" else "Column"
    return {key: {"Expression": {"SourceRef": {"Source": ALIAS[f["entity"]]}}, "Property": f["prop"]}}


def lit(v: str) -> dict:
    return {"expr": {"Literal": {"Value": v}}}


def title_obj(text: str) -> dict:
    return {"title": [{"properties": {"show": lit("true"), "text": lit(f"'{text}'"),
                                      "fontSize": lit("12D"), "bold": lit("true")}}]}


def container(name: str, x, y, w, h, z, single: dict) -> dict:
    cfg = {"name": name,
           "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
           "singleVisual": single}
    return {"config": json.dumps(cfg), "filters": "[]", "height": float(h), "width": float(w),
            "x": float(x), "y": float(y), "z": float(z)}


def data_visual(vtype: str, roles: dict[str, list[dict]], order_by=None, objects=None, vc=None,
                display_names=None) -> dict:
    fields = [f for fs in roles.values() for f in fs]
    used = []
    for f in fields:
        if f["entity"] not in used:
            used.append(f["entity"])
    query = {"Version": 2,
             "From": [{"Name": ALIAS[e], "Entity": e, "Type": 0} for e in used],
             "Select": [select_item(f) for f in fields]}
    if order_by:
        f, direction = order_by
        query["OrderBy"] = [{"Direction": direction, "Expression": expr_of(f)}]
    sv = {"visualType": vtype,
          "projections": {role: [dict({"queryRef": f["ref"]}, **({"active": True} if i == 0 and f["kind"] == "c" else {}))
                                 for i, f in enumerate(fs)] for role, fs in roles.items()},
          "prototypeQuery": query,
          "drillFilterOtherVisuals": True}
    if display_names:
        sv["columnProperties"] = {k: {"displayName": v} for k, v in display_names.items()}
    if objects:
        sv["objects"] = objects
    sv["vcObjects"] = vc or {}
    return sv


def textbox(runs: list[tuple[str, str, bool, str]]) -> dict:
    return {"visualType": "textbox", "drillFilterOtherVisuals": True,
            "objects": {"general": [{"properties": {"paragraphs": [
                {"textRuns": [{"value": v, "textStyle": dict({"fontSize": size, "color": color},
                                                             **({"fontWeight": "bold"} if bold else {}))}
                              for v, size, bold, color in runs]}]}}]},
            "vcObjects": {}}


def write_report(base: Path) -> None:
    base.mkdir(parents=True, exist_ok=True)
    rev, orders, aov = fld("m", "Orders", "Total Revenue"), fld("m", "Orders", "Total Orders"), fld("m", "Orders", "AOV")
    late, review, yoy = fld("m", "Orders", "Late Rate"), fld("m", "Orders", "Avg Review"), fld("m", "Orders", "Revenue YoY %")
    item_rev = fld("m", "Categories", "Item Revenue")
    month_start, cat = fld("c", "Date", "Month Start"), fld("c", "Categories", "product_category")
    state, region, pay = fld("c", "Orders", "customer_state"), fld("c", "Region", "Region"), fld("c", "Orders", "payment_type")
    date_col = fld("c", "Date", "Date")

    vcs = []
    z = iter(range(0, 100000, 1000))
    vcs.append(container(hexid("title"), 24, 10, 760, 46, next(z), textbox([
        ("Olist E-commerce · Sales Performance", "20pt", True, "#1F2A44"),
        ("   Jan 2017 – Aug 2018", "12pt", False, "#6B7280")])))

    def slicer(key, f, x, w, title, between=False):
        objects = {"data": [{"properties": {"mode": lit("'Between'" if between else "'Dropdown'")}}]}
        vc = {"title": [{"properties": {"show": lit("true"), "text": lit(f"'{title}'")}}]}
        return container(hexid(key), x, 8, w, 62, next(z),
                         data_visual("slicer", {"Values": [f]}, objects=objects, vc=vc))

    vcs.append(slicer("sl_date", date_col, 790, 220, "Purchase date", between=True))
    vcs.append(slicer("sl_region", region, 1020, 110, "Region"))
    vcs.append(slicer("sl_pay", pay, 1140, 120, "Payment"))

    cards = [("card_rev", rev, "Revenue"), ("card_orders", orders, "Orders"), ("card_aov", aov, "AOV"),
             ("card_repeat", fld("m", "Orders", "Repeat Order Rate"), "Repeat order rate"), ("card_late", late, "Late delivery rate"),
             ("card_review", review, "Avg review score")]
    cw, gap, x0 = 196, 12, 24
    for i, (key, f, label) in enumerate(cards):
        objs = {"labels": [{"properties": {"fontSize": lit("22D"), "color": {"solid": {"color": lit("'#1F2A44'")}}}}],
                "categoryLabels": [{"properties": {"show": lit("true")}}]}
        vc = {"border": [{"properties": {"show": lit("true"), "color": {"solid": {"color": lit("'#E5E7EB'")}},
                                         "radius": lit("6D")}}]}
        vcs.append(container(hexid(key), x0 + i * (cw + gap), 80, cw, 90, next(z),
                             data_visual("card", {"Values": [f]}, objects=objs, vc=vc,
                                         display_names={f["ref"]: label})))

    vcs.append(container(hexid("line"), 24, 186, 760, 250, next(z), data_visual(
        "lineChart", {"Category": [month_start], "Y": [rev]}, order_by=(month_start, 1),
        vc=title_obj("Monthly revenue"), display_names={month_start["ref"]: "Month"})))
    vcs.append(container(hexid("bar"), 800, 186, 456, 250, next(z), data_visual(
        "clusteredBarChart", {"Category": [cat], "Y": [item_rev]}, order_by=(item_rev, 2),
        vc=title_obj("Item revenue by category (sorted)"), display_names={cat["ref"]: "Category"})))

    vcs.append(container(hexid("state_bar"), 24, 452, 460, 256, next(z), data_visual(
        "clusteredBarChart", {"Category": [state], "Y": [rev]}, order_by=(rev, 2),
        vc=title_obj("Revenue by customer state"), display_names={state["ref"]: "State"})))
    vcs.append(container(hexid("table"), 500, 452, 756, 256, next(z), data_visual(
        "tableEx", {"Values": [state, rev, orders, aov, late, review]}, order_by=(rev, 2),
        vc=title_obj("State scorecard"),
        display_names={state["ref"]: "State", rev["ref"]: "Revenue", orders["ref"]: "Orders",
                       aov["ref"]: "AOV", late["ref"]: "Late rate", review["ref"]: "Avg review"})))

    section = {"config": "{}", "displayName": "Sales Overview", "displayOption": 1, "filters": "[]",
               "height": 720.0, "name": "ReportSection" + hexid("page")[:20], "ordinal": 0,
               "visualContainers": vcs, "width": 1280.0}
    report = {
        "config": json.dumps({"version": "5.43",
                              "themeCollection": {"baseTheme": {"name": "CY23SU04", "version": "5.43", "type": 2}},
                              "activeSectionIndex": 0, "defaultDrillFilterOtherVisuals": True,
                              "settings": {"useNewFilterPaneExperience": True, "allowChangeFilterTypes": True,
                                           "useStylableVisualContainerHeader": True, "exportDataMode": 1}}),
        "filters": "[]",
        "layoutOptimization": 0,
        "resourcePackages": [{"resourcePackage": {"disabled": False, "items": [
            {"name": "CY23SU04", "path": "BaseThemes/CY23SU04.json", "type": 202}],
            "name": "SharedResources", "type": 2}}],
        "sections": [section],
    }
    (base / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    theme_dir = base / "StaticResources" / "SharedResources" / "BaseThemes"
    theme_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(THEME_SRC, theme_dir / "CY23SU04.json")
    (base / "definition.pbir").write_text(json.dumps(
        {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}, "byConnection": None}},
        indent=2))
    (base / ".platform").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": NAME},
        "config": {"version": "2.0", "logicalId": tag("report-logical")}}, indent=2))


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    write_model(OUT / f"{NAME}.SemanticModel")
    write_report(OUT / f"{NAME}.Report")
    (OUT / f"{NAME}.pbip").write_text(json.dumps(
        {"version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
         "settings": {"enableAutoRecovery": True}}, indent=2))
    (OUT / ".gitignore").write_text("**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            print(p.relative_to(OUT), p.stat().st_size)


if __name__ == "__main__":
    main()
