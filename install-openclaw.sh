#!/usr/bin/env bash
# Install this plugin's Instant Dashboard skill into OpenClaw.

set -euo pipefail

PLUGIN_DIR="$(cd "$(dirname "$0")" && pwd)"
SKILL_DIR="$PLUGIN_DIR/skills/instant-dashboard"

if [ ! -f "$SKILL_DIR/SKILL.md" ]; then
  echo "ERROR: Instant Dashboard skill not found at $SKILL_DIR" >&2
  exit 1
fi

bash "$SKILL_DIR/install_openclaw.sh"
