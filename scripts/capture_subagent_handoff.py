#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path

from common import compact_timestamp, ensure_kind_dirs, ensure_root, filename_stamp, slugify, utc_now, write_markdown


def infer_domain_tag(task_type: str, agents: tuple[str, str]) -> str:
    text = " ".join([task_type, *agents]).lower()
    if "finance" in text:
        return "finance"
    if "education" in text:
        return "education"
    if "dev" in text or "arch" in text or "code" in text or "ops" in text:
        return "dev"
    return "general"


def infer_strategy(outcome: str, source_agent: str, target_agent: str) -> tuple[str, float]:
    if outcome in {"blocked", "failed"}:
        return "anti-patterns", 0.57
    if source_agent == "main" and target_agent != "main":
        return "routing", 0.82
    return "handoff", 0.76


def normalize_consumers(source_agent: str, target_agent: str, domain_tag: str) -> list[str]:
    seen: list[str] = []
    for value in (source_agent, target_agent, f"tag:{domain_tag}"):
        if value and value not in seen:
            seen.append(value)
    return seen


def build_body(title: str, summary: str, why_items: list[str], anti_items: list[str], evidence_items: list[str]) -> str:
    lines = [f"# {title}", "", summary]
    if why_items:
        lines.extend(["", "## Why It Worked"])
        lines.extend(f"- {item}" for item in why_items)
    if anti_items:
        lines.extend(["", "## Anti-Case"])
        lines.extend(f"- {item}" for item in anti_items)
    if evidence_items:
        lines.extend(["", "## Evidence"])
        lines.extend(f"- {item}" for item in evidence_items)
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture one strategy candidate from a subagent handoff.")
    parser.add_argument("--workspace-root", required=True, help="Path to the proactive workspace root.")
    parser.add_argument("--source-agent", required=True, help="Agent delegating or receiving the result.")
    parser.add_argument("--target-agent", required=True, help="Subagent or specialist agent.")
    parser.add_argument("--task-type", required=True, help="Task type such as dev_design or finance_research.")
    parser.add_argument("--task", required=True, help="Task assigned to the subagent.")
    parser.add_argument("--outcome", required=True, choices=["success", "partial", "blocked", "failed"], help="Outcome of the handoff.")
    parser.add_argument("--summary", required=True, help="Short result summary.")
    parser.add_argument("--recommendation", default="", help="Recommended future routing or handoff rule.")
    parser.add_argument("--project", default="", help="Optional project or domain scope value.")
    parser.add_argument("--score", type=float, help="Optional explicit score override.")
    parser.add_argument("--root", help="Optional SELF-IMPROVE root override. Defaults to <workspace-root>/SELF-IMPROVE.")
    args = parser.parse_args()

    workspace_root = Path(args.workspace_root).expanduser().resolve()
    target_root = Path(args.root).expanduser().resolve() if args.root else workspace_root / "SELF-IMPROVE"
    root = ensure_root(target_root)
    ensure_kind_dirs(root)

    domain_tag = infer_domain_tag(args.task_type, (args.source_agent, args.target_agent))
    strategy_kind, default_score = infer_strategy(args.outcome, args.source_agent, args.target_agent)
    score = round(args.score if args.score is not None else default_score, 4)
    title = (
        f"Route {args.task_type} tasks to {args.target_agent}"
        if strategy_kind == "routing"
        else f"Handoff from {args.source_agent} to {args.target_agent}"
        if strategy_kind == "handoff"
        else f"Avoid failed handoff from {args.source_agent} to {args.target_agent}"
    )

    summary = args.recommendation.strip() or args.summary.strip()
    why_items = [args.summary.strip()]
    anti_items = []
    if strategy_kind == "anti-patterns":
        anti_items.append("当交接阻塞或失败时，不要默认继续沿用同一路由。")
    elif strategy_kind == "routing":
        anti_items.append("若任务核心不是该专家域，不要机械地继续路由到同一个专家。")
    else:
        anti_items.append("若主控仍缺少上下文整合，不要把交接完成误判为任务已闭环。")

    evidence_items = [
        f"source_agent={args.source_agent}",
        f"target_agent={args.target_agent}",
        f"task_type={args.task_type}",
        f"task={args.task}",
        f"outcome={args.outcome}",
        f"summary={args.summary}",
    ]
    if args.recommendation.strip():
        evidence_items.append(f"recommendation={args.recommendation.strip()}")

    created_at = utc_now()
    candidate_id = f"si_{compact_timestamp(created_at)}_{slugify(title)}"
    metadata = {
        "candidate_id": candidate_id,
        "created_at": created_at,
        "producer_agent": args.source_agent,
        "task_type": args.task_type,
        "strategy_kind": strategy_kind,
        "scope": {"level": "project" if args.project.strip() else "workspace", "value": args.project.strip()},
        "consumers": normalize_consumers(args.source_agent, args.target_agent, domain_tag),
        "score": score,
        "status": "candidate",
        "evidence_count": 1,
    }

    path = root / "INBOX" / f"{filename_stamp(created_at)}__{candidate_id}.md"
    write_markdown(path, metadata, build_body(title, summary, why_items, anti_items, evidence_items))

    print(
        json.dumps(
            {
                "candidate_id": candidate_id,
                "path": str(path),
                "strategy_kind": strategy_kind,
                "task_type": args.task_type,
                "score": score,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
