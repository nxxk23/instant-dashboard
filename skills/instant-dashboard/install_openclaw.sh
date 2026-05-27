#!/usr/bin/env bash
# Install Instant Dashboard into OpenClaw as a symlink.

set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
DEST_ROOT="${OPENCLAW_SKILLS_DIR:-$HOME/.openclaw/skills}"
SKILL_NAME="${OPENCLAW_SKILL_NAME:-instant-dashboard.skill}"
DEST="$DEST_ROOT/$SKILL_NAME"

mkdir -p "$DEST_ROOT"

if [ -L "$DEST" ]; then
  CURRENT="$(readlink "$DEST")"
  if [ "$CURRENT" = "$SRC" ]; then
    echo "Already installed: $DEST -> $SRC"
    exit 0
  fi
  rm "$DEST"
elif [ -e "$DEST" ]; then
  echo "ERROR: $DEST already exists and is not a symlink." >&2
  echo "Move it away first, or set OPENCLAW_SKILLS_DIR to another location." >&2
  exit 1
fi

ln -s "$SRC" "$DEST"

echo "Installed OpenClaw skill:"
echo "  $DEST -> $SRC"
echo ""
echo "Run:"
echo "  bash $DEST/run.sh --input /path/to/data.csv"
