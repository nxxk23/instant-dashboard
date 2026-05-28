#!/usr/bin/env bash
# OpenClaw-friendly entrypoint for Instant Dashboard.

set -euo pipefail

SKILL_DIR="$(cd "$(dirname "$0")" && pwd)"
INPUT=""
OUT=""
TITLE=""
MAX_ROWS="0"
PROFILE="0"
RETAIN_DAYS="${INSTANT_DASHBOARD_RETAIN_DAYS:-30}"
CLEANUP="1"

resolve_input() {
  local raw="$1"
  local candidate=""
  local name=""
  local inbound_dir="${OPENCLAW_INBOUND_DIR:-$HOME/.openclaw/media/inbound}"

  if [ -f "$raw" ]; then
    printf '%s\n' "$raw"
    return 0
  fi

  case "$raw" in
    media://inbound/*)
      name="${raw#media://inbound/}"
      candidate="$inbound_dir/$name"
      if [ -f "$candidate" ]; then
        printf '%s\n' "$candidate"
        return 0
      fi
      ;;
  esac

  name="$(basename "$raw")"
  candidate="$inbound_dir/$name"
  if [ -f "$candidate" ]; then
    printf '%s\n' "$candidate"
    return 0
  fi

  return 1
}

usage() {
  cat >&2 <<'EOF'
Usage:
  bash run.sh --input <file.csv|file.tsv|file.json|file.xlsx> [--out dashboard.html]
  bash run.sh --input <file.csv> --title "Sales Dashboard"
  bash run.sh --input media://inbound/file.csv
  bash run.sh --input <file.csv> --profile

Options:
  --input     Source dataset path. Required.
  --out       Output HTML or JSON path. Defaults to ~/.openclaw/media/outbound/instant-dashboard/YYYY/MM.
  --title     Dashboard title.
  --max-rows  Maximum rows embedded in HTML. 0 means all rows. Default: 0.
  --retain-days
              Delete generated dashboards/profiles older than this many days. Default: 30.
  --no-cleanup
              Skip retention cleanup for this run.
  --profile   Write a JSON data profile instead of dashboard HTML.
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --input)
      INPUT="${2:-}"
      shift 2
      ;;
    --out)
      OUT="${2:-}"
      shift 2
      ;;
    --title)
      TITLE="${2:-}"
      shift 2
      ;;
    --max-rows)
      MAX_ROWS="${2:-}"
      shift 2
      ;;
    --retain-days)
      RETAIN_DAYS="${2:-}"
      shift 2
      ;;
    --no-cleanup)
      CLEANUP="0"
      shift
      ;;
    --profile)
      PROFILE="1"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage
      exit 1
      ;;
  esac
done

if [ -z "$INPUT" ]; then
  usage
  exit 1
fi

if ! RESOLVED_INPUT="$(resolve_input "$INPUT")"; then
  echo "ERROR: input file not found: $INPUT" >&2
  echo "Looked for basename in: ${OPENCLAW_INBOUND_DIR:-$HOME/.openclaw/media/inbound}" >&2
  exit 1
fi
INPUT="$RESOLVED_INPUT"

OUT_ROOT="${OPENCLAW_OUTBOUND_DIR:-$HOME/.openclaw/media/outbound}/instant-dashboard"
OUT_DIR="$OUT_ROOT/$(date +%Y)/$(date +%m)"
mkdir -p "$OUT_DIR"

if [ "$CLEANUP" = "1" ]; then
  find "$OUT_ROOT" -type f \( -name '*-dashboard-*.html' -o -name '*-profile-*.json' \) -mtime +"$RETAIN_DAYS" -delete 2>/dev/null || true
fi

BASE="$(basename "$INPUT")"
BASE="${BASE%.*}"
STAMP="$(date +%Y%m%d-%H%M%S)"

if [ -z "$OUT" ]; then
  if [ "$PROFILE" = "1" ]; then
    OUT="$OUT_DIR/${BASE}-profile-$STAMP.json"
  else
    OUT="$OUT_DIR/${BASE}-dashboard-$STAMP.html"
  fi
fi

if [ "$PROFILE" = "1" ]; then
  python3 "$SKILL_DIR/scripts/profile_data.py" "$INPUT" --out "$OUT" --max-rows "$MAX_ROWS"
else
  CMD=(python3 "$SKILL_DIR/scripts/generate_dashboard.py" "$INPUT" --out "$OUT" --max-rows "$MAX_ROWS")
  if [ -n "$TITLE" ]; then
    CMD+=(--title "$TITLE")
  fi
  "${CMD[@]}" >/dev/null
fi

echo "$OUT"
