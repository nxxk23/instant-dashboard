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


def clean_rows(rows: list[dict[str, Any]], columns: list[str], max_rows: int) -> list[dict[str, Any]]:
    cleaned: list[dict[str, Any]] = []
    for row in rows[:max_rows]:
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


def render_dashboard(input_path: Path, output_path: Path, title: str | None, max_rows: int) -> None:
    rows, headers = load_rows(input_path)
    columns = headers or sorted({key for row in rows for key in row.keys()})
    profile = profile_file(input_path, max_rows=max_rows)
    profile["meta"]["title"] = title or input_path.stem.replace("_", " ").replace("-", " ").title()
    payload = {
        "meta": profile["meta"],
        "profile": {"columns": profile["columns"], "insights": profile["insights"]},
        "charts": recommend_charts(profile["columns"]),
        "rows": clean_rows(rows, columns, max_rows),
    }

    template = (ASSETS_DIR / "dashboard_template.html").read_text(encoding="utf-8")
    css = (ASSETS_DIR / "theme.css").read_text(encoding="utf-8")
    html = (
        template
        .replace("__TITLE__", escape_html(payload["meta"]["title"]))
        .replace("__CSS__", css)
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
    parser.add_argument("--max-rows", type=int, default=5000, help="Maximum rows embedded into the HTML artifact.")
    args = parser.parse_args()

    render_dashboard(args.input, args.out, args.title, args.max_rows)
    print(args.out.resolve())


if __name__ == "__main__":
    main()
