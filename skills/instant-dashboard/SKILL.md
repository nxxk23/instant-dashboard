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
bash ~/.openclaw/skills/instant-dashboard/run.sh --input /path/to/data.csv
```

The dashboard is written to `~/.openclaw/media/outbound/` by default.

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
