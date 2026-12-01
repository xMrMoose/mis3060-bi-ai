# 03_filter_audit.py
# HW7 Part D.4: list every report-, page- and visual-level filter, every saved slicer selection and
# every edited interaction, straight from the saved report definition (PBIR JSON in
# dashboard/hw07.Report/definition), so the filter audit in README.md is evidence, not memory.
# Writes reports/filter_audit.csv.
# Author: Jonah Karst
# Generated: 2026-11-30 (drafted in Claude Code)
#
# Run from the repo root:  python hw07/scripts/03_filter_audit.py
# Note: Power BI writes a visual's *automatic* filters (one per field on the visual, with no
# condition) to visual.json only after the filter pane has been opened. Those filters never
# restrict data; every filter with a condition is always saved, and those are what this lists.

import json
import sys
from pathlib import Path

import pandas as pd

HW_DIR = Path(__file__).resolve().parent.parent
DEFINITION = HW_DIR / "dashboard" / "hw07.Report" / "definition"
OUTPUT = HW_DIR / "reports" / "filter_audit.csv"


def field_name(expr):
    for kind in ("Column", "Measure"):
        if kind in (expr or {}):
            e = expr[kind]
            return f"{e['Expression']['SourceRef'].get('Entity', '?')}[{e['Property']}]"
    return json.dumps(expr)[:60]


def literal(v):
    s = v.get("Literal", {}).get("Value", "?")
    return s[:-1] if s.endswith(("L", "D")) and s[:-1].lstrip("-").replace(".", "").isdigit() else s.strip("'")


def condition_text(filter_def):
    """Human-readable WHERE clause for the common shapes (In, Not In, Comparison)."""
    if not filter_def:
        return "(no condition: shows all values)"
    parts = []
    for where in filter_def.get("Where", []):
        cond = where.get("Condition", {})
        negate = "Not" in cond
        cond = cond.get("Not", {}).get("Expression", cond)
        if "In" in cond:
            values = [", ".join(literal(v) for v in row) for row in cond["In"].get("Values", [])]
            parts.append(("not in " if negate else "in ") + "{" + "; ".join(values) + "}")
        elif "Comparison" in cond:
            c = cond["Comparison"]
            ops = {0: "=", 1: ">", 2: ">=", 3: "<", 4: "<="}
            parts.append(f"{ops.get(c.get('ComparisonKind'), '?')} {literal(c.get('Right', {}))}")
        else:
            parts.append(json.dumps(cond)[:80])
    return " AND ".join(parts) or "(no condition: shows all values)"


def filters_of(config, level, page, visual=""):
    rows = []
    for f in (config or {}).get("filters", []):
        rows.append({"level": level, "page": page, "visual": visual, "kind": f.get("type", ""),
                     "field": field_name(f.get("field")), "condition": condition_text(f.get("filter")),
                     "how_created": f.get("howCreated", "")})
    return rows


def main():
    if not DEFINITION.exists():
        print(f"Missing {DEFINITION}")
        return 2
    rows = []
    report = json.loads((DEFINITION / "report.json").read_text(encoding="utf-8"))
    rows += filters_of(report.get("filterConfig"), "report", "(all pages)")
    pages_meta = json.loads((DEFINITION / "pages" / "pages.json").read_text(encoding="utf-8"))
    for page_id in pages_meta["pageOrder"]:
        page_dir = DEFINITION / "pages" / page_id
        page = json.loads((page_dir / "page.json").read_text(encoding="utf-8"))
        name = page["displayName"]
        rows += filters_of(page.get("filterConfig"), "page", name)
        binding = page.get("pageBinding")
        if binding and binding.get("type") == "Drillthrough":
            keep = binding.get("acceptsFilterContext", "Default") != "None"
            fields = ", ".join(field_name(p.get("fieldExpr")) for p in binding.get("parameters", []))
            rows.append({"level": "page", "page": name, "visual": "", "kind": "Drill-through",
                         "field": fields, "condition": f"Keep all filters = {'On' if keep else 'Off'}",
                         "how_created": "pageBinding"})
        for i in page.get("visualInteractions", []):
            rows.append({"level": "interaction", "page": name, "visual": f"{i['source']} -> {i['target']}",
                         "kind": "Edited interaction", "field": "", "condition": i["type"],
                         "how_created": "User"})
        for vdir in sorted((page_dir / "visuals").iterdir()):
            v = json.loads((vdir / "visual.json").read_text(encoding="utf-8"))
            vname = v["name"]
            rows += filters_of(v.get("filterConfig"), "visual", name, vname)
            visual = v.get("visual", {})
            if visual.get("visualType") == "slicer":
                field = field_name(visual["query"]["queryState"]["Values"]["projections"][0]["field"])
                saved = None
                for g in visual.get("objects", {}).get("general", []):
                    saved = g.get("properties", {}).get("filter", {}).get("filter") or saved
                rows.append({"level": "slicer", "page": name, "visual": vname, "kind": "Slicer selection",
                             "field": field, "condition": condition_text(saved), "how_created": "saved state"})
    audit = pd.DataFrame(rows)
    OUTPUT.parent.mkdir(exist_ok=True)
    audit.to_csv(OUTPUT, index=False)
    with pd.option_context("display.max_colwidth", 70, "display.width", 250):
        print(audit.to_string(index=False))
    print(f"\nwrote {len(audit)} rows to {OUTPUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
