---
name: instant-dashboard
description: >
  Generate polished, interactive, single-file HTML dashboards from CSV, JSON,
  Excel, or other tabular data. Use when the user uploads data, asks to explore
  a dataset, wants charts, filters, a searchable table, automatic insights, or
  a dashboard artifact without running a persistent server or database.
---

# Instant Dashboard

Create a beautiful interactive dashboard artifact from a tabular dataset.

## Core Rule

Prefer a static HTML dashboard. Do not create a persistent database or start a
long-running server unless the user explicitly asks for a hosted app.

## Quick Start

For a user-provided file path:

```bash
bash {baseDir}/run.sh --input INPUT_FILE
```

The output is a self-contained `.html` file that can be opened directly.

For OpenClaw inbound media attachments, pass either the real inbound file path,
the `media://inbound/...` URI, or the filename/path shown in the message:

```bash
bash {baseDir}/run.sh --input media://inbound/file.csv
bash {baseDir}/run.sh --input file.csv
```

If the exact input path does not exist, `run.sh` automatically looks for the
same basename in `~/.openclaw/media/inbound/`.

For follow-up analytical questions, use the source data or a compact profile:

```bash
python3 {baseDir}/scripts/profile_data.py INPUT_FILE --out PROFILE_JSON
```

## OpenClaw Install

For OpenClaw, install by symlink so the source remains editable:

```bash
bash {baseDir}/install_openclaw.sh
```

This creates:

```text
~/.openclaw/skills/instant-dashboard -> {baseDir}
```

Then OpenClaw agents can call:

```bash
bash ~/.openclaw/skills/instant-dashboard.skill/run.sh --input /path/to/data.csv
```

The dashboard is written to `~/.openclaw/media/outbound/` by default.
OpenClaw output is organized under:

```text
~/.openclaw/media/outbound/instant-dashboard/YYYY/MM/
```

Generated dashboard/profile artifacts older than 30 days are deleted on each
run unless `--no-cleanup` is passed.

## Workflow

1. Locate the user's dataset on disk.
2. Generate a dashboard HTML file with `scripts/generate_dashboard.py`.
3. Return the absolute path to the HTML file and a short summary of the most
   useful findings.
4. If the user asks questions about the data, analyze the source file directly
   in the agent rather than embedding an LLM service in the dashboard.

## Dashboard Standards

The generated dashboard should include:

- KPI summary cards
- automatic chart recommendations
- client-side filters
- searchable and sortable data table
- column profile panel
- missing-value summary
- responsive, polished styling
- no backend dependency

## Size and Retention

By default, `run.sh` embeds all rows in the HTML artifact (`--max-rows 0`).
Use `--max-rows N` only when the file is too large for chat preview or browser
performance.

Practical guidance:

- Best experience: up to about 10k rows or 25 MB of generated HTML.
- Usable in a browser: often 50k rows if columns are moderate.
- For larger files, create a sampled dashboard with `--max-rows` and answer
  analytical questions from the source data/profile instead.

## Supported Inputs

- CSV and TSV with Python standard library
- JSON arrays or objects with Python standard library
- Excel files when `pandas` and an Excel engine are available

If Excel support is unavailable, tell the user to provide CSV or install the
missing Python package.

## Design Direction

Use the bundled `assets/dashboard_template.html` and `assets/theme.css`.
Keep the interface quiet, dense, and useful: sidebar summary, tabbed main area,
charts first, data table second, profiles third.
