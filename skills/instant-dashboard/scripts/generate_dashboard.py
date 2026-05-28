#!/usr/bin/env python3
"""Generate a single-file interactive HTML dashboard from tabular data."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from profile_data import load_rows, profile_file, to_date, to_number


BASE_DIR = Path(__file__).resolve().parents[1]
ASSETS_DIR = BASE_DIR / "assets"


def limit_rows(rows: list[dict[str, Any]], max_rows: int) -> list[dict[str, Any]]:
    return rows if max_rows <= 0 else rows[:max_rows]


def clean_rows(rows: list[dict[str, Any]], columns: list[str], max_rows: int) -> list[dict[str, Any]]:
    cleaned: list[dict[str, Any]] = []
    for row in limit_rows(rows, max_rows):
        item: dict[str, Any] = {}
        for column in columns:
            value = row.get(column)
            number = to_number(value)
            date = to_date(value)
            if number is not None:
                item[column] = number
            elif date is not None:
                item[column] = date
            else:
                item[column] = value
        cleaned.append(item)
    return cleaned


def recommend_charts(columns: list[dict[str, Any]]) -> list[dict[str, Any]]:
    numeric = [col for col in columns if col["type"] == "number"]
    categories = [col for col in columns if col["type"] == "category"]
    dates = [col for col in columns if col["type"] == "date"]
    charts: list[dict[str, Any]] = []

    if dates and numeric:
        charts.append({
            "kind": "line",
            "x": dates[0]["name"],
            "y": numeric[0]["name"],
            "title": f"{numeric[0]['name']} over time",
            "subtitle": f"Trend by {dates[0]['name']}",
        })
    for category in categories[:2]:
        if numeric:
            charts.append({
                "kind": "bar",
                "x": category["name"],
                "y": numeric[0]["name"],
                "title": f"{numeric[0]['name']} by {category['name']}",
                "subtitle": "Top categories by summed value",
            })
        else:
            charts.append({
                "kind": "bar",
                "x": category["name"],
                "y": None,
                "title": f"Rows by {category['name']}",
                "subtitle": "Top categories by row count",
            })
    for column in numeric[:2]:
        charts.append({
            "kind": "histogram",
            "x": column["name"],
            "title": f"{column['name']} distribution",
            "subtitle": "Binned numeric distribution",
        })
    if len(numeric) >= 2:
        charts.append({
            "kind": "scatter",
            "x": numeric[0]["name"],
            "y": numeric[1]["name"],
            "title": f"{numeric[0]['name']} vs {numeric[1]['name']}",
            "subtitle": "Numeric relationship",
        })
    return charts[:6]


def format_number(value: Any) -> str:
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, float):
        return f"{value:,.2f}".rstrip("0").rstrip(".")
    return str(value)


def render_column_list(columns: list[dict[str, Any]]) -> str:
    return "".join(
        '<div class="column-item" title="{name}">'
        '<span class="column-name">{name}</span>'
        '<span class="type-pill">{type}</span>'
        '</div>'.format(name=escape_html(col["name"]), type=escape_html(col["type"]))
        for col in columns
    )


def render_insights(insights: list[dict[str, str]]) -> str:
    if not insights:
        return '<div class="insight">No notable automatic insights found.</div>'
    return "".join(
        '<div class="insight"><small>{kind}</small>{text}</div>'.format(
            kind=escape_html(item["kind"]),
            text=escape_html(item["text"]),
        )
        for item in insights
    )


def render_filter_grid(columns: list[dict[str, Any]]) -> str:
    cards = []
    for col in [c for c in columns if c["type"] == "category" and len(c["top_values"]) > 1][:8]:
        options = '<option value="">All</option>' + "".join(
            '<option value="{value}">{value} ({count})</option>'.format(
                value=escape_html(item["value"]),
                count=format_number(item["count"]),
            )
            for item in col["top_values"][:30]
        )
        cards.append(
            '<div class="filter-card"><label>{name}</label><select data-filter="{name}">{options}</select></div>'.format(
                name=escape_html(col["name"]),
                options=options,
            )
        )
    return "".join(cards)


def render_chart_grid(charts: list[dict[str, Any]]) -> str:
    if not charts:
        return '<div class="empty">No chartable columns were detected.</div>'
    return "".join(
        '<article class="chart-card">'
        '<div class="chart-head"><div><h3>{title}</h3><p>{subtitle}</p></div>'
        '<span class="chart-kind">{kind}</span></div>'
        '<div class="empty">Open this HTML file directly in a browser to use the interactive chart.</div>'
        '</article>'.format(
            title=escape_html(chart["title"]),
            subtitle=escape_html(chart["subtitle"]),
            kind=escape_html(chart["kind"]),
        )
        for chart in charts
    )


def render_preview_table(rows: list[dict[str, Any]], columns: list[str]) -> str:
    if not rows:
        return "<tbody><tr><td>No rows found.</td></tr></tbody>"
    header = "".join(f"<th>{escape_html(column)}</th>" for column in columns)
    body = "".join(
        "<tr>{cells}</tr>".format(
            cells="".join(f"<td>{escape_html(row.get(column, ''))}</td>" for column in columns)
        )
        for row in rows
    )
    return f"<thead><tr>{header}</tr></thead><tbody>{body}</tbody>"


def render_dashboard(input_path: Path, output_path: Path, title: str | None, max_rows: int) -> None:
    rows, headers = load_rows(input_path)
    columns = headers or sorted({key for row in rows for key in row.keys()})
    profile = profile_file(input_path, max_rows=max_rows if max_rows > 0 else None)
    profile["meta"]["title"] = title or input_path.stem.replace("_", " ").replace("-", " ").title()
    cleaned_rows = clean_rows(rows, columns, max_rows)
    charts = recommend_charts(profile["columns"])
    payload = {
        "meta": profile["meta"],
        "profile": {"columns": profile["columns"], "insights": profile["insights"]},
        "charts": charts,
        "rows": cleaned_rows,
    }

    template = (ASSETS_DIR / "dashboard_template.html").read_text(encoding="utf-8")
    css = (ASSETS_DIR / "theme.css").read_text(encoding="utf-8")
    subtitle = f"{format_number(profile['meta']['rows'])} rows, {format_number(profile['meta']['columns'])} columns"
    html = (
        template
        .replace("__TITLE__", escape_html(payload["meta"]["title"]))
        .replace("__CSS__", css)
        .replace("__DATASET_NAME__", escape_html(profile["meta"]["filename"]))
        .replace("__ROW_COUNT__", format_number(profile["meta"]["rows"]))
        .replace("__COLUMN_COUNT__", format_number(profile["meta"]["columns"]))
        .replace("__MISSING_COUNT__", format_number(profile["meta"]["missing_cells"]))
        .replace("__CHART_COUNT__", format_number(len(charts)))
        .replace("__COLUMN_LIST__", render_column_list(profile["columns"]))
        .replace("__INSIGHT_LIST__", render_insights(profile["insights"]))
        .replace("__DASHBOARD_TITLE__", escape_html(payload["meta"]["title"]))
        .replace("__DASHBOARD_SUBTITLE__", escape_html(subtitle))
        .replace("__FILTER_GRID__", render_filter_grid(profile["columns"]))
        .replace("__CHART_GRID__", render_chart_grid(charts))
        .replace("__PREVIEW_TABLE__", render_preview_table(cleaned_rows, columns))
        .replace("__DATA__", json.dumps(payload, ensure_ascii=False).replace("</", "<\\/"))
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")


def escape_html(value: Any) -> str:
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--title")
    parser.add_argument("--max-rows", type=int, default=0, help="Maximum rows embedded into the HTML artifact. 0 means all rows.")
    args = parser.parse_args()

    render_dashboard(args.input, args.out, args.title, args.max_rows)
    print(args.out.resolve())


if __name__ == "__main__":
    main()
