#!/usr/bin/env python3

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from common import (
    compact_timestamp,
    ensure_kind_dirs,
    ensure_root,
    filename_stamp,
    normalize_scope,
    read_markdown,
    safe_float,
    slugify,
    utc_now,
    write_markdown,
)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def extract_first_bullet(section_name: str, content: str) -> str:
    pattern = rf"## {re.escape(section_name)}\n((?:- .*\n?)*)"
    match = re.search(pattern, content)
    if not match:
        return ""
    lines = [line.strip()[2:] for line in match.group(1).splitlines() if line.strip().startswith("- ")]
    return lines[0] if lines else ""


def get_todos(content: str) -> list[str]:
    todo_match = re.search(r"## TODO\n((?:- \[.\] .*\n?)*)", content)
    if not todo_match:
        return []
    todos: list[str] = []
    for line in todo_match.group(1).splitlines():
        stripped = line.strip()
        if stripped.startswith("- [ ] "):
            todos.append(stripped[6:])
    return todos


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


def load_registry_entry(workspace_root: Path, agent: str) -> dict:
    path = workspace_root / "AGENT-REGISTRY" / "agents.json"
    if path.exists():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            agents = payload.get("agents", [])
            if isinstance(agents, list):
                for entry in agents:
                    if isinstance(entry, dict) and str(entry.get("id", "")).strip() == agent:
                        return entry
        except json.JSONDecodeError:
            pass

    return {
        "id": agent,
        "task_type": "general",
        "domain_tags": [],
        "consumers": [agent],
        "project_file": "",
    }


def build_candidate(agent: str, workspace_root: Path) -> dict:
    entry = load_registry_entry(workspace_root, agent)
    task_type = str(entry.get("task_type", "general")).strip() or "general"
    domain_tags = [str(item).strip() for item in entry.get("domain_tags", []) if str(item).strip()]
    consumers = [str(item).strip() for item in entry.get("consumers", []) if str(item).strip()] or [agent]
    domain_tag = domain_tags[0] if domain_tags else "general"
    project_file = str(entry.get("project_file", "")).strip()
    scope_level = "project" if project_file else "workspace"
    scope_value = Path(project_file).parent.name if project_file else ""
    session_path = workspace_root / "AGENTS" / agent / "SESSION-STATE.md"
    queue_path = workspace_root / "AGENTS" / agent / "TASK-QUEUE.md"
    project_path = workspace_root / project_file if project_file else Path()

    session = read_text(session_path)
    queue = read_text(queue_path)
    project_state = read_text(project_path)

    current_focus = extract_first_bullet("Current Focus", session)
    next_step = extract_first_bullet("Next Step", session)
    blocker = extract_first_bullet("Blockers", session)
    project_hint = extract_first_bullet("Next", project_state) or extract_first_bullet("Rules", project_state)
    todos = get_todos(queue)

    if blocker and blocker != "无":
        strategy_kind = "anti-patterns"
        summary = "当 heartbeat 发现明确阻塞时，先升级阻塞信息，不要伪造推进建议。"
        title = "Escalate blockers before generating the next step"
        score = 0.58
        why_items = ["先暴露阻塞，比生成虚假的下一步更可靠。"]
        anti_items = ["若阻塞已解除且 SESSION-STATE 已更新，不要继续沿用旧阻塞策略。"]
    elif next_step:
        strategy_kind = "planning"
        summary = "优先复用 SESSION-STATE 里的 Next Step 作为 heartbeat 建议，避免重复推导。"
        title = "Reuse explicit next step from session state"
        score = 0.74
        why_items = ["显式下一步来自当前执行态，通常比重新推导更贴近现场。"]
        anti_items = ["若 Next Step 明显过期，先整理 SESSION-STATE，再生成建议。"]
    elif todos:
        strategy_kind = "planning"
        summary = "当 SESSION-STATE 缺少 Next Step 时，回退到 TASK-QUEUE 的首个未完成 TODO。"
        title = "Fallback to the first unchecked TODO"
        score = 0.71
        why_items = ["TODO 列表通常是当前 agent 最直接的执行入口。"]
        anti_items = ["若 TODO 已失真或批量过期，不要直接拿首项作为建议。"]
    elif project_hint:
        strategy_kind = "retrieval"
        summary = "当局部执行态缺少明确下一步时，从项目事实层的 Next 或 Rules 回退生成建议。"
        title = "Fallback to project facts when local state is thin"
        score = 0.68
        why_items = ["项目事实层能在执行态不完整时提供稳定约束。"]
        anti_items = ["涉及全局原则或跨项目规范时，不能只看项目事实层。"]
    else:
        strategy_kind = "compaction"
        summary = "当 heartbeat 无法提取当前聚焦和下一步时，先整理 SESSION-STATE，再继续执行。"
        title = "Compact session state before continuing"
        score = 0.63
        why_items = ["先恢复最小执行态，比继续盲推更稳。"]
        anti_items = ["若只是某个字段缺失，但项目和 TODO 都清晰，不必立刻做全量整理。"]

    evidence_items = [
        f"agent={agent}",
        f"focus={current_focus or '未定义'}",
        f"next_step={next_step or '未定义'}",
        f"first_todo={todos[0] if todos else '无'}",
        f"project_hint={project_hint or '无'}",
        f"blocker={blocker or '无'}",
    ]

    return {
        "title": title,
        "summary": summary,
        "strategy_kind": strategy_kind,
        "task_type": task_type,
        "producer_agent": agent,
        "scope": normalize_scope({"level": scope_level, "value": scope_value}),
        "consumers": list(consumers),
        "score": safe_float(score),
        "body": build_body(title, summary, why_items, anti_items, evidence_items),
        "domain_tag": domain_tag,
        "fingerprint_basis": {
            "agent": agent,
            "strategy_kind": strategy_kind,
            "task_type": task_type,
            "current_focus": current_focus or "",
            "next_step": next_step or "",
            "blocker": blocker or "",
            "first_todo": todos[0] if todos else "",
            "project_hint": project_hint or "",
        },
    }


def ledger_path(root: Path) -> Path:
    return root / "INDEX" / "heartbeat-ledger.json"


def fingerprint(candidate: dict) -> str:
    payload = json.dumps(candidate.get("fingerprint_basis", {}), ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(payload.encode("utf-8")).hexdigest()


def load_ledger(root: Path) -> dict:
    path = ledger_path(root)
    if not path.exists():
        return {"agents": {}}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"agents": {}}
    if not isinstance(payload, dict):
        return {"agents": {}}
    agents = payload.get("agents")
    if not isinstance(agents, dict):
        payload["agents"] = {}
    return payload


def write_ledger(root: Path, payload: dict) -> None:
    ledger_path(root).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def current_strategy_kind(entry: dict) -> str:
    return (
        str(entry.get("last_skip_strategy_kind", "")).strip()
        or str(entry.get("last_strategy_kind", "")).strip()
        or str(entry.get("latest_strategy_kind", "")).strip()
    )


def should_skip(root: Path, agent: str, candidate: dict) -> bool:
    ledger = load_ledger(root)
    entry = ledger.get("agents", {}).get(agent, {})
    if not isinstance(entry, dict):
        return False
    return str(entry.get("last_fingerprint", "")).strip() == fingerprint(candidate)


def update_ledger(root: Path, agent: str, candidate: dict, candidate_id: str, created_at: str, path: Path, pruned: list[str]) -> None:
    ledger = load_ledger(root)
    agents = ledger.setdefault("agents", {})
    previous = agents.get(agent, {})
    previous_strategy = current_strategy_kind(previous) if isinstance(previous, dict) else ""
    current_strategy = str(candidate.get("strategy_kind", "")).strip()
    same_strategy_streak = 1
    if current_strategy and previous_strategy == current_strategy and isinstance(previous, dict):
        same_strategy_streak = int(previous.get("same_strategy_streak", 0) or 0) + 1
    agents[agent] = {
        "last_candidate_id": candidate_id,
        "last_title": str(candidate.get("title", "")).strip(),
        "last_strategy_kind": current_strategy,
        "last_task_type": str(candidate.get("task_type", "")).strip(),
        "last_scope": candidate.get("scope", {}),
        "last_path": str(path),
        "last_pruned_paths": pruned,
        "last_fingerprint": fingerprint(candidate),
        "latest_event": "emit",
        "latest_event_at": created_at,
        "latest_strategy_kind": current_strategy,
        "skip_streak": 0,
        "same_strategy_streak": same_strategy_streak,
        "updated_at": created_at,
    }
    write_ledger(root, ledger)


def record_skip(root: Path, agent: str, candidate: dict) -> None:
    ledger = load_ledger(root)
    agents = ledger.setdefault("agents", {})
    entry = agents.setdefault(agent, {})
    skipped_at = utc_now()
    current_strategy = str(candidate.get("strategy_kind", "")).strip()
    previous_strategy = current_strategy_kind(entry)
    previous_event = str(entry.get("latest_event", "")).strip()
    previous_skip_streak = int(entry.get("skip_streak", 0) or 0)
    previous_same_strategy = int(entry.get("same_strategy_streak", 0) or 0)
    entry["last_skip_at"] = skipped_at
    entry["last_skip_reason"] = "heartbeat state unchanged"
    entry["last_skip_title"] = str(candidate.get("title", "")).strip()
    entry["last_skip_strategy_kind"] = current_strategy
    entry["last_skip_task_type"] = str(candidate.get("task_type", "")).strip()
    entry["last_skip_scope"] = candidate.get("scope", {})
    entry["last_fingerprint"] = fingerprint(candidate)
    entry["latest_event"] = "skip"
    entry["latest_event_at"] = skipped_at
    entry["latest_strategy_kind"] = current_strategy
    entry["skip_streak"] = previous_skip_streak + 1 if previous_event == "skip" else 1
    entry["same_strategy_streak"] = previous_same_strategy + 1 if previous_strategy == current_strategy else 1
    write_ledger(root, ledger)


def prune_planning_inbox(root: Path, candidate: dict) -> list[str]:
    if str(candidate.get("strategy_kind", "")).strip() != "planning":
        return []

    removed: list[str] = []
    target_scope = candidate.get("scope", {}) if isinstance(candidate.get("scope"), dict) else {}
    for path in sorted((root / "INBOX").glob("*.md")):
        meta, body = read_markdown(path)
        if str(meta.get("strategy_kind", "")).strip() != "planning":
            continue
        if str(meta.get("producer_agent", "")).strip() != str(candidate.get("producer_agent", "")).strip():
            continue
        if str(meta.get("task_type", "")).strip() != str(candidate.get("task_type", "")).strip():
            continue
        scope = meta.get("scope", {}) if isinstance(meta.get("scope"), dict) else {}
        if str(scope.get("level", "")).strip() != str(target_scope.get("level", "")).strip():
            continue
        if str(scope.get("value", "")).strip() != str(target_scope.get("value", "")).strip():
            continue
        heading = body.splitlines()[0].strip() if body.splitlines() else ""
        title = heading[2:].strip() if heading.startswith("# ") else ""
        if title != str(candidate.get("title", "")).strip():
            continue
        path.unlink()
        removed.append(str(path))
    return removed


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture one strategy candidate from a proactive heartbeat context.")
    parser.add_argument("--workspace-root", required=True, help="Path to the proactive workspace root.")
    parser.add_argument("--agent", required=True, help="Agent id.")
    parser.add_argument("--root", help="Optional SELF-IMPROVE root override. Defaults to <workspace-root>/SELF-IMPROVE.")
    args = parser.parse_args()

    workspace_root = Path(args.workspace_root).expanduser().resolve()
    target_root = Path(args.root).expanduser().resolve() if args.root else workspace_root / "SELF-IMPROVE"

    root = ensure_root(target_root)
    ensure_kind_dirs(root)

    candidate = build_candidate(args.agent, workspace_root)
    if should_skip(root, args.agent, candidate):
        record_skip(root, args.agent, candidate)
        print(
            json.dumps(
                {
                    "skipped": True,
                    "reason": "heartbeat state unchanged",
                    "agent": args.agent,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    created_at = utc_now()
    candidate_id = f"si_{compact_timestamp(created_at)}_{slugify(candidate['title'])}"
    metadata = {
        "candidate_id": candidate_id,
        "created_at": created_at,
        "producer_agent": candidate["producer_agent"],
        "task_type": candidate["task_type"],
        "strategy_kind": candidate["strategy_kind"],
        "scope": candidate["scope"],
        "consumers": candidate["consumers"],
        "score": candidate["score"],
        "status": "candidate",
        "evidence_count": 1,
    }

    pruned = prune_planning_inbox(root, candidate)
    path = root / "INBOX" / f"{filename_stamp(created_at)}__{candidate_id}.md"
    write_markdown(path, metadata, candidate["body"])
    update_ledger(root, args.agent, candidate, candidate_id, created_at, path, pruned)
    print(
        json.dumps(
            {
                "candidate_id": candidate_id,
                "path": str(path),
                "strategy_kind": candidate["strategy_kind"],
                "task_type": candidate["task_type"],
                "score": candidate["score"],
                "pruned": pruned,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
