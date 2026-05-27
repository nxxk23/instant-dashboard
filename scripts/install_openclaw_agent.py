#!/usr/bin/env python3
"""Install the Dashboard Analyst OpenClaw agent from this plugin."""

from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PLUGIN_DIR = Path(__file__).resolve().parents[1]
TEMPLATE_DIR = PLUGIN_DIR / "openclaw-agent" / "dashboard-analyst"


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def copy_workspace(src: Path, dest: Path, force: bool) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        if item.name.startswith("."):
            continue
        target = dest / item.name
        if target.exists() and not force:
            continue
        if item.is_dir():
            if target.exists() and force:
                shutil.rmtree(target)
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)


def default_model(config: dict[str, Any]) -> dict[str, Any] | None:
    model = (
        config.get("agents", {})
        .get("defaults", {})
        .get("model")
    )
    return model if isinstance(model, dict) else None


def upsert_agent(config: dict[str, Any], agent: dict[str, Any]) -> bool:
    agents = config.setdefault("agents", {})
    agent_list = agents.setdefault("list", [])
    for existing in agent_list:
        if existing.get("id") == agent["id"]:
            changed = False
            for key, value in agent.items():
                if existing.get(key) != value:
                    existing[key] = value
                    changed = True
            return changed
    agent_list.append(agent)
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent-id", default="dashboard-analyst")
    parser.add_argument("--agent-name", default="Dashboard Analyst")
    parser.add_argument("--openclaw-home", type=Path, default=Path.home() / ".openclaw")
    parser.add_argument("--model", help="Optional primary model id for this agent.")
    parser.add_argument("--force-workspace", action="store_true", help="Overwrite existing workspace template files.")
    args = parser.parse_args()

    openclaw_home = args.openclaw_home.expanduser().resolve()
    config_path = openclaw_home / "openclaw.json"
    workspace_dir = openclaw_home / "workspace" / args.agent_id
    agent_dir = openclaw_home / "agents" / args.agent_id / "agent"

    if not TEMPLATE_DIR.exists():
        raise SystemExit(f"Agent template not found: {TEMPLATE_DIR}")

    config = load_json(config_path)
    copy_workspace(TEMPLATE_DIR, workspace_dir, args.force_workspace)
    agent_dir.mkdir(parents=True, exist_ok=True)

    agent_entry: dict[str, Any] = {
        "id": args.agent_id,
        "name": args.agent_name,
        "workspace": str(workspace_dir),
        "agentDir": str(agent_dir),
    }
    if args.model:
        agent_entry["model"] = {"primary": args.model}
    else:
        model = default_model(config)
        if model:
            agent_entry["model"] = model

    changed = upsert_agent(config, agent_entry)
    if changed:
        if config_path.exists():
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            shutil.copy2(config_path, config_path.with_suffix(config_path.suffix + f".bak-{stamp}"))
        write_json(config_path, config)

    print("Installed OpenClaw agent:")
    print(f"  id        : {args.agent_id}")
    print(f"  workspace : {workspace_dir}")
    print(f"  agentDir  : {agent_dir}")
    print(f"  config    : {config_path}")
    if changed:
        print("  status    : openclaw.json updated")
    else:
        print("  status    : already up to date")


if __name__ == "__main__":
    main()
