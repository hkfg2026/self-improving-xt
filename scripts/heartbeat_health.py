from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


def parse_timestamp(value: str) -> datetime | None:
    text = str(value).strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def load_ledger(root: Path) -> dict[str, Any]:
    path = root / "INDEX" / "heartbeat-ledger.json"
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
        return {"agents": {}}
    return payload


def latest_event(entry: dict[str, Any]) -> tuple[str, str]:
    emit_at = str(entry.get("updated_at", "")).strip()
    skip_at = str(entry.get("last_skip_at", "")).strip()
    emit_ts = parse_timestamp(emit_at)
    skip_ts = parse_timestamp(skip_at)
    if skip_ts and (emit_ts is None or skip_ts >= emit_ts):
        return "skip", skip_at
    if emit_ts:
        return "emit", emit_at
    if skip_at:
        return "skip", skip_at
    return "unknown", ""


def build_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    agents = payload.get("agents", {})
    if not isinstance(agents, dict):
        return rows

    for agent, raw_entry in agents.items():
        if not isinstance(raw_entry, dict):
            continue
        event_kind, event_at = latest_event(raw_entry)
        if event_kind == "skip":
            title = str(raw_entry.get("last_skip_title", "")).strip() or str(raw_entry.get("last_title", "")).strip()
            strategy_kind = str(raw_entry.get("last_skip_strategy_kind", "")).strip() or str(raw_entry.get("last_strategy_kind", "")).strip()
            task_type = str(raw_entry.get("last_skip_task_type", "")).strip() or str(raw_entry.get("last_task_type", "")).strip()
            scope = raw_entry.get("last_skip_scope") or raw_entry.get("last_scope") or {}
        else:
            title = str(raw_entry.get("last_title", "")).strip()
            strategy_kind = str(raw_entry.get("last_strategy_kind", "")).strip()
            task_type = str(raw_entry.get("last_task_type", "")).strip()
            scope = raw_entry.get("last_scope") or {}

        rows.append(
            {
                "agent": str(agent),
                "latest_event": event_kind,
                "latest_at": event_at,
                "title": title,
                "strategy_kind": strategy_kind,
                "task_type": task_type,
                "scope": scope if isinstance(scope, dict) else {},
                "last_candidate_id": str(raw_entry.get("last_candidate_id", "")).strip(),
                "last_path": str(raw_entry.get("last_path", "")).strip(),
                "last_pruned_paths": raw_entry.get("last_pruned_paths", []),
                "updated_at": str(raw_entry.get("updated_at", "")).strip(),
                "last_skip_at": str(raw_entry.get("last_skip_at", "")).strip(),
                "last_skip_reason": str(raw_entry.get("last_skip_reason", "")).strip(),
                "skip_streak": int(raw_entry.get("skip_streak", 0) or 0),
                "same_strategy_streak": int(raw_entry.get("same_strategy_streak", 0) or 0),
            }
        )

    def sort_key(row: dict[str, Any]) -> tuple[float, str]:
        timestamp = parse_timestamp(str(row.get("latest_at", "")))
        return (timestamp.timestamp() if timestamp else 0.0, str(row.get("agent", "")))

    return sorted(rows, key=sort_key, reverse=True)


def scope_label(scope: dict[str, Any]) -> str:
    level = str(scope.get("level", "")).strip()
    value = str(scope.get("value", "")).strip()
    if level and value:
        return f"{level}:{value}"
    return level or value or "-"


def thresholds_for(strategy_kind: str) -> dict[str, int]:
    profiles = {
        "compaction": {"skip_warning": 3, "skip_critical": 4, "same_warning": 3, "same_critical": 5},
        "planning": {"skip_warning": 4, "skip_critical": 6, "same_warning": 6, "same_critical": 8},
        "retrieval": {"skip_warning": 3, "skip_critical": 5, "same_warning": 4, "same_critical": 6},
        "anti-patterns": {"skip_warning": 2, "skip_critical": 4, "same_warning": 3, "same_critical": 5},
    }
    return profiles.get(strategy_kind, {"skip_warning": 3, "skip_critical": 5, "same_warning": 4, "same_critical": 6})


def recommendation_for(strategy_kind: str) -> str:
    mapping = {
        "compaction": "补全 SESSION-STATE 的 Current Focus 和 Next Step；若确实空转，降低该 agent heartbeat 频率。",
        "planning": "检查 Next Step 和 TASK-QUEUE 首项是否长期不变；若任务稳定无变化，可降低 heartbeat 频率。",
        "retrieval": "补充 PROJECTS 下的 Next/Rules 或项目事实，避免长期依赖回退建议。",
        "anti-patterns": "阻塞未解除时先升级给主控，不要继续重复 heartbeat。",
    }
    return mapping.get(strategy_kind, "检查 SESSION-STATE、TASK-QUEUE 和项目事实是否长期未更新。")


def assess_health(row: dict[str, Any]) -> dict[str, Any]:
    strategy_kind = str(row.get("strategy_kind", "")).strip()
    latest_event = str(row.get("latest_event", "")).strip()
    skip_streak = int(row.get("skip_streak", 0) or 0)
    same_strategy_streak = int(row.get("same_strategy_streak", 0) or 0)
    thresholds = thresholds_for(strategy_kind)
    reasons: list[str] = []
    level = "ok"

    if latest_event == "skip":
        if skip_streak >= thresholds["skip_critical"]:
            level = "critical"
            reasons.append(f"连续 {skip_streak} 次未产出新候选")
        elif skip_streak >= thresholds["skip_warning"]:
            level = "warning"
            reasons.append(f"连续 {skip_streak} 次未产出新候选")

    if same_strategy_streak >= thresholds["same_critical"]:
        level = "critical"
        reasons.append(f"连续 {same_strategy_streak} 次停留在 {strategy_kind}")
    elif same_strategy_streak >= thresholds["same_warning"] and level != "critical":
        level = "warning"
        reasons.append(f"连续 {same_strategy_streak} 次停留在 {strategy_kind}")

    return {
        "level": level,
        "reasons": reasons,
        "recommendation": recommendation_for(strategy_kind) if reasons else "",
    }


def level_rank(level: str) -> int:
    return {"ok": 0, "warning": 1, "critical": 2}.get(str(level).strip(), 0)


def filter_rows(rows: list[dict[str, Any]], agent: str = "", alerts_only: bool = False) -> list[dict[str, Any]]:
    filtered = rows
    if agent:
        filtered = [row for row in filtered if row.get("agent") == agent]
    if alerts_only:
        filtered = [row for row in filtered if assess_health(row).get("level") != "ok"]
    return filtered
