# TOOLS.md

## Instant Dashboard

Installed skill path:

```text
~/.openclaw/skills/instant-dashboard.skill
```

Create dashboard:

```bash
bash ~/.openclaw/skills/instant-dashboard.skill/run.sh --input /path/to/data.csv
```

Create profile:

```bash
bash ~/.openclaw/skills/instant-dashboard.skill/run.sh --input /path/to/data.csv --profile
```

Default output directory:

```text
~/.openclaw/media/outbound/instant-dashboard/YYYY/MM
```

Generated dashboard/profile files older than 30 days are cleaned up by `run.sh`
unless `--no-cleanup` is passed.
