#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path
from heartbeat_health import assess_health, build_rows, filter_rows, load_ledger, scope_label


def render_text(rows: list[dict[str, Any]], limit: int, verbose: bool) -> str:
    visible = rows if limit <= 0 else rows[:limit]
    if not visible:
        return "No heartbeat ledger entries."

    blocks: list[str] = []
    for row in visible:
        health = assess_health(row)
        blocks.append(
            " | ".join(
                [
                    str(row.get("agent", "")),
                    str(health.get("level", "")) or "ok",
                    str(row.get("latest_event", "")) or "-",
                    str(row.get("latest_at", "")) or "-",
                    str(row.get("strategy_kind", "")) or "-",
                    str(row.get("title", "")) or "-",
                ]
            )
        )
        if not verbose:
            continue
        blocks.append(f"  task_type: {row.get('task_type', '') or '-'}")
        blocks.append(f"  scope: {scope_label(row.get('scope', {}))}")
        blocks.append(f"  last_emit: {row.get('updated_at', '') or '-'}")
        blocks.append(f"  last_skip: {row.get('last_skip_at', '') or '-'}")
        blocks.append(f"  skip_reason: {row.get('last_skip_reason', '') or '-'}")
        blocks.append(f"  skip_streak: {row.get('skip_streak', 0)}")
        blocks.append(f"  same_strategy_streak: {row.get('same_strategy_streak', 0)}")
        reasons = health.get("reasons", [])
        blocks.append(f"  health_reasons: {'；'.join(reasons) if reasons else '-'}")
        blocks.append(f"  recommendation: {health.get('recommendation', '') or '-'}")
        blocks.append(f"  path: {row.get('last_path', '') or '-'}")
        pruned = row.get("last_pruned_paths", [])
        if isinstance(pruned, list) and pruned:
            blocks.append(f"  pruned: {len(pruned)}")
            for path in pruned:
                blocks.append(f"    - {path}")
        else:
            blocks.append("  pruned: 0")
    return "\n".join(blocks)


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect the heartbeat dedupe ledger under SELF-IMPROVE/INDEX.")
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--agent")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--alerts-only", action="store_true")
    args = parser.parse_args()

    root = args.root.expanduser().resolve()
    rows = build_rows(load_ledger(root))
    rows = filter_rows(rows, agent=args.agent or "", alerts_only=args.alerts_only)

    if args.json:
        rendered_rows = []
        for row in rows if args.limit <= 0 else rows[: args.limit]:
            rendered = dict(row)
            rendered.update(assess_health(row))
            rendered_rows.append(rendered)
        print(
            json.dumps(
                {
                    "root": str(root),
                    "total_agents": len(rows),
                    "agents": rendered_rows,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    print(render_text(rows, args.limit, args.verbose))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
