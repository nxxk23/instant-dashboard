#!/usr/bin/env python3
"""Profile tabular data for Instant Dashboard."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from datetime import datetime
from pathlib import Path
from statistics import mean
from typing import Any


MISSING = {"", "na", "n/a", "null", "none", "nan", "-"}


def is_missing(value: Any) -> bool:
    return value is None or str(value).strip().lower() in MISSING


def to_number(value: Any) -> float | None:
    if is_missing(value):
        return None
    try:
        result = float(str(value).replace(",", "").strip())
    except ValueError:
        return None
    return result if math.isfinite(result) else None


def to_date(value: Any) -> str | None:
    if is_missing(value):
        return None
    text = str(value).strip()
    formats = (
        "%Y-%m-%d",
        "%Y-%m-%d %H:%M:%S",
        "%m/%d/%Y",
        "%d/%m/%Y",
        "%Y/%m/%d",
        "%d-%m-%Y",
        "%m-%d-%Y",
    )
    for fmt in formats:
        try:
            return datetime.strptime(text[:19], fmt).date().isoformat()
        except ValueError:
            pass
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return None


def normalize_value(value: Any) -> Any:
    if is_missing(value):
        return None
    if isinstance(value, (int, float)) and math.isfinite(float(value)):
        return value
    return str(value).strip()


def load_rows(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    suffix = path.suffix.lower()
    if suffix in {".csv", ".tsv"}:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            dialect = csv.excel_tab if suffix == ".tsv" else csv.excel
            reader = csv.DictReader(handle, dialect=dialect)
            rows = [{key or "column": normalize_value(value) for key, value in row.items()} for row in reader]
            return rows, list(reader.fieldnames or [])
    if suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for value in data.values():
                if isinstance(value, list):
                    data = value
                    break
        if not isinstance(data, list):
            raise ValueError("JSON input must be an array of objects or an object containing an array.")
        rows = [item if isinstance(item, dict) else {"value": item} for item in data]
        columns = sorted({key for row in rows for key in row.keys()})
        return [{column: normalize_value(row.get(column)) for column in columns} for row in rows], columns
    if suffix in {".xlsx", ".xls"}:
        try:
            import pandas as pd  # type: ignore
        except ImportError as exc:
            raise RuntimeError("Excel input requires pandas and an Excel engine. Export to CSV or install pandas/openpyxl.") from exc
        frame = pd.read_excel(path)
        frame = frame.where(pd.notnull(frame), None)
        rows = frame.to_dict(orient="records")
        return [{key: normalize_value(value) for key, value in row.items()} for row in rows], [str(c) for c in frame.columns]
    raise ValueError(f"Unsupported input type: {suffix}. Use CSV, TSV, JSON, or Excel.")


def infer_type(values: list[Any]) -> str:
    present = [value for value in values if not is_missing(value)]
    if not present:
        return "empty"
    numeric = sum(1 for value in present if to_number(value) is not None)
    dates = sum(1 for value in present if to_date(value) is not None)
    unique = len({str(value) for value in present})
    if numeric / len(present) >= 0.85:
        return "number"
    if dates / len(present) >= 0.75:
        return "date"
    if unique <= max(20, len(present) * 0.2):
        return "category"
    return "text"


def column_profile(name: str, values: list[Any]) -> dict[str, Any]:
    present = [value for value in values if not is_missing(value)]
    col_type = infer_type(values)
    top = Counter(str(value) for value in present).most_common(12)
    numbers = [to_number(value) for value in present]
    numbers = [value for value in numbers if value is not None]
    dates = [to_date(value) for value in present]
    dates = [value for value in dates if value is not None]
    minimum: Any = None
    maximum: Any = None
    average: float | None = None
    if col_type == "number" and numbers:
        minimum, maximum, average = min(numbers), max(numbers), mean(numbers)
    elif col_type == "date" and dates:
        minimum, maximum = min(dates), max(dates)
    return {
        "name": name,
        "type": col_type,
        "missing": len(values) - len(present),
        "unique": len({str(value) for value in present}),
        "min": minimum,
        "max": maximum,
        "mean": average,
        "top_values": [{"value": key, "count": count} for key, count in top],
    }


def build_insights(rows: list[dict[str, Any]], columns: list[dict[str, Any]]) -> list[dict[str, str]]:
    insights: list[dict[str, str]] = []
    row_count = len(rows)
    missing_cols = sorted(columns, key=lambda c: c["missing"], reverse=True)
    if missing_cols and missing_cols[0]["missing"]:
        col = missing_cols[0]
        pct = col["missing"] / max(1, row_count) * 100
        insights.append({"kind": "Missing data", "text": f"{col['name']} has the most missing values ({pct:.1f}% of rows)."})
    for col in columns:
        if col["type"] == "category" and col["top_values"]:
            top = col["top_values"][0]
            pct = top["count"] / max(1, row_count) * 100
            if pct >= 35:
                insights.append({"kind": "Concentration", "text": f"{top['value']} is the most common {col['name']} value ({pct:.1f}% of rows)."})
                break
    for col in columns:
        if col["type"] == "number" and col["mean"] is not None:
            insights.append({"kind": "Numeric range", "text": f"{col['name']} ranges from {col['min']} to {col['max']} with an average of {col['mean']:.2f}."})
            break
    return insights[:5]


def profile_file(path: Path, max_rows: int | None = None) -> dict[str, Any]:
    rows, headers = load_rows(path)
    if max_rows:
        rows = rows[:max_rows]
    columns = headers or sorted({key for row in rows for key in row.keys()})
    normalized_rows = [{column: normalize_value(row.get(column)) for column in columns} for row in rows]
    profiles = [column_profile(column, [row.get(column) for row in normalized_rows]) for column in columns]
    return {
        "meta": {
            "filename": path.name,
            "rows": len(normalized_rows),
            "columns": len(columns),
            "missing_cells": sum(col["missing"] for col in profiles),
        },
        "columns": profiles,
        "insights": build_insights(normalized_rows, profiles),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--max-rows", type=int)
    args = parser.parse_args()

    profile = profile_file(args.input, args.max_rows)
    text = json.dumps(profile, ensure_ascii=False, indent=2)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
