#!/usr/bin/env bash
# OpenClaw-friendly entrypoint for Instant Dashboard.

set -euo pipefail

SKILL_DIR="$(cd "$(dirname "$0")" && pwd)"
INPUT=""
OUT=""
TITLE=""
MAX_ROWS="5000"
PROFILE="0"

usage() {
  cat >&2 <<'EOF'
Usage:
  bash run.sh --input <file.csv|file.tsv|file.json|file.xlsx> [--out dashboard.html]
  bash run.sh --input <file.csv> --title "Sales Dashboard"
  bash run.sh --input <file.csv> --profile

Options:
  --input     Source dataset path. Required.
  --out       Output HTML or JSON path. Defaults to ~/.openclaw/media/outbound.
  --title     Dashboard title.
  --max-rows  Maximum rows embedded in HTML. Default: 5000.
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

if [ ! -f "$INPUT" ]; then
  echo "ERROR: input file not found: $INPUT" >&2
  exit 1
fi

OUT_DIR="${OPENCLAW_OUTBOUND_DIR:-$HOME/.openclaw/media/outbound}"
mkdir -p "$OUT_DIR"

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
  "${CMD[@]}"
fi

echo "$OUT"
