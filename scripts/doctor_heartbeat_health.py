#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path

from heartbeat_health import assess_health, build_rows, filter_rows, level_rank, load_ledger


def render_summary(rows: list[dict], fail_on: str) -> str:
    if not rows:
        return "self-improve doctor | max=ok | critical=0 | warning=0 | ok=0"

    critical = 0
    warning = 0
    ok = 0
    max_level = "ok"
    lines = []
    for row in rows:
        health = assess_health(row)
        level = str(health.get("level", "ok"))
        if level == "critical":
            critical += 1
        elif level == "warning":
            warning += 1
        else:
            ok += 1
        if level_rank(level) > level_rank(max_level):
            max_level = level
        if level == "ok":
            continue
        reasons = "；".join(health.get("reasons", []))
        recommendation = str(health.get("recommendation", "")).strip()
        suffix = f" | 建议：{recommendation}" if recommendation else ""
        lines.append(f"- {row.get('agent', '')} | {level} | {reasons}{suffix}")

    summary = f"self-improve doctor | max={max_level} | critical={critical} | warning={warning} | ok={ok} | fail_on={fail_on}"
    return "\n".join([summary, *lines]) if lines else summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate heartbeat-ledger health and optionally fail on warning or critical alerts.")
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--agent")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--fail-on", choices=("none", "warning", "critical"), default="critical")
    parser.add_argument("--alerts-only", action="store_true")
    args = parser.parse_args()

    root = args.root.expanduser().resolve()
    rows = build_rows(load_ledger(root))
    rows = filter_rows(rows, agent=args.agent or "", alerts_only=args.alerts_only)
    visible = rows if args.limit <= 0 else rows[: args.limit]

    max_level = "ok"
    rendered = []
    for row in visible:
        health = assess_health(row)
        rendered_row = dict(row)
        rendered_row.update(health)
        rendered.append(rendered_row)
        level = str(health.get("level", "ok"))
        if level_rank(level) > level_rank(max_level):
            max_level = level

    if args.json:
        print(
            json.dumps(
                {
                    "root": str(root),
                    "fail_on": args.fail_on,
                    "max_level": max_level,
                    "total_agents": len(rows),
                    "agents": rendered,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(render_summary(visible, args.fail_on))

    if args.fail_on != "none" and level_rank(max_level) >= level_rank(args.fail_on):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
