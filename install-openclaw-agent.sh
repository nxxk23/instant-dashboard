#!/usr/bin/env bash
# Install Instant Dashboard skill and a companion OpenClaw agent.

set -euo pipefail

PLUGIN_DIR="$(cd "$(dirname "$0")" && pwd)"

bash "$PLUGIN_DIR/install-openclaw.sh"
python3 "$PLUGIN_DIR/scripts/install_openclaw_agent.py" "$@"
