#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path

from common import (
    body_summary,
    ensure_kind_dirs,
    ensure_root,
    first_heading,
    normalize_consumer,
    read_markdown,
    section_lines,
    slugify,
    unique_sorted,
    utc_now,
    write_markdown,
)


def merge_bullets(existing: list[str], incoming: list[str]) -> list[str]:
    cleaned = [item[2:].strip() if item.startswith("- ") else item.strip() for item in existing + incoming]
    return unique_sorted([item for item in cleaned if item])


def render_pattern_body(title: str, summary: str, why_items: list[str], anti_items: list[str], sources: list[str]) -> str:
    lines = [f"# {title}", "", summary]

    if why_items:
        lines.extend(["", "## Why It Worked"])
        lines.extend(f"- {item}" for item in why_items)

    if anti_items:
        lines.extend(["", "## Anti-Case"])
        lines.extend(f"- {item}" for item in anti_items)

    lines.extend(["", "## Evidence"])
    lines.extend(f"- {item}" for item in sources)
    return "\n".join(lines)


def update_pattern(pattern_path: Path, candidate_meta: dict, candidate_body: str) -> dict:
    title = first_heading(candidate_body) or body_summary(candidate_body) or "Strategy Pattern"
    summary = body_summary(candidate_body)
    incoming_why = section_lines(candidate_body, "Why It Worked")
    incoming_anti = section_lines(candidate_body, "Anti-Case")
    candidate_id = str(candidate_meta.get("candidate_id"))
    candidate_score = float(candidate_meta.get("score", 0.0))
    candidate_evidence = max(int(candidate_meta.get("evidence_count", 1)), 1)

    if pattern_path.exists():
        existing_meta, existing_body = read_markdown(pattern_path)
        prior_evidence = max(int(existing_meta.get("evidence_count", 0)), 0)
        prior_average = float(existing_meta.get("average_score", existing_meta.get("score", 0.0)))
        total_score = prior_average * prior_evidence + candidate_score * candidate_evidence
        evidence_count = prior_evidence + candidate_evidence
        average_score = round(total_score / evidence_count, 4)
        consumers = unique_sorted(
            [normalize_consumer(item) for item in existing_meta.get("consumers", []) + candidate_meta.get("consumers", [])]
        )
        source_candidates = unique_sorted(
            [str(item).strip() for item in existing_meta.get("source_candidates", []) + [candidate_id] if str(item).strip()]
        )
        why_items = merge_bullets(section_lines(existing_body, "Why It Worked"), incoming_why)
        anti_items = merge_bullets(section_lines(existing_body, "Anti-Case"), incoming_anti)
    else:
        evidence_count = candidate_evidence
        average_score = round(candidate_score, 4)
        consumers = unique_sorted([normalize_consumer(item) for item in candidate_meta.get("consumers", [])])
        source_candidates = [candidate_id]
        why_items = merge_bullets([], incoming_why)
        anti_items = merge_bullets([], incoming_anti)

    metadata = {
        "pattern_id": pattern_id(candidate_meta, title),
        "strategy_kind": candidate_meta["strategy_kind"],
        "task_type": candidate_meta["task_type"],
        "producer_agent": "system",
        "scope": candidate_meta["scope"],
        "consumers": consumers,
        "average_score": average_score,
        "score": average_score,
        "status": "pattern",
        "evidence_count": evidence_count,
        "source_candidates": source_candidates,
        "updated_at": utc_now(),
    }
    write_markdown(pattern_path, metadata, render_pattern_body(title, summary, why_items, anti_items, source_candidates))
    return metadata


def pattern_id(candidate_meta: dict, title: str) -> str:
    scope = candidate_meta["scope"]
    parts = [
        "pattern",
        candidate_meta["strategy_kind"],
        candidate_meta["task_type"],
        scope["level"] or "workspace",
        slugify(title),
    ]
    return "_".join(parts)


def pattern_filename(candidate_meta: dict, title: str) -> str:
    scope_level = candidate_meta["scope"]["level"] or "workspace"
    return f"{candidate_meta['task_type']}--{scope_level}--{slugify(title)}.md"


def promote_pattern(promoted_path: Path, pattern_meta: dict, pattern_body: str) -> dict:
    metadata = {
        "promoted_id": pattern_meta["pattern_id"].replace("pattern_", "promoted_", 1),
        "strategy_kind": pattern_meta["strategy_kind"],
        "task_type": pattern_meta["task_type"],
        "producer_agent": "system",
        "scope": pattern_meta["scope"],
        "consumers": pattern_meta.get("consumers", []),
        "average_score": pattern_meta["average_score"],
        "score": pattern_meta["score"],
        "status": "promoted",
        "evidence_count": pattern_meta["evidence_count"],
        "source_candidates": pattern_meta.get("source_candidates", []),
        "promoted_at": utc_now(),
    }
    write_markdown(promoted_path, metadata, pattern_body)
    return metadata


def parse_kind_overrides(values: list[str], caster) -> dict[str, float | int]:
    overrides: dict[str, float | int] = {}
    for raw in values:
        text = str(raw).strip()
        if not text or "=" not in text:
            continue
        kind, value = text.split("=", 1)
        kind = kind.strip()
        value = value.strip()
        if not kind or not value:
            continue
        try:
            overrides[kind] = caster(value)
        except (TypeError, ValueError):
            continue
    return overrides


def threshold_for(kind: str, overrides: dict[str, float | int], default):
    return overrides.get(kind, default)


def main() -> int:
    parser = argparse.ArgumentParser(description="Aggregate strategy candidates and promote stable patterns.")
    parser.add_argument("--root", required=True, help="Path to the SELF-IMPROVE root.")
    parser.add_argument("--pattern-threshold", type=float, default=0.60, help="Minimum candidate score for pattern aggregation.")
    parser.add_argument("--promote-threshold", type=float, default=0.90, help="Minimum pattern average score for promotion.")
    parser.add_argument("--min-evidence", type=int, default=3, help="Minimum evidence count for promotion.")
    parser.add_argument("--kind-pattern-threshold", action="append", default=[], help="Optional per-kind pattern threshold, e.g. planning=0.75")
    parser.add_argument("--kind-promote-threshold", action="append", default=[], help="Optional per-kind promote threshold, e.g. planning=0.96")
    parser.add_argument("--kind-min-evidence", action="append", default=[], help="Optional per-kind min evidence, e.g. planning=4")
    args = parser.parse_args()

    root = ensure_root(Path(args.root).resolve())
    ensure_kind_dirs(root)
    pattern_thresholds = parse_kind_overrides(args.kind_pattern_threshold, float)
    promote_thresholds = parse_kind_overrides(args.kind_promote_threshold, float)
    min_evidence_thresholds = parse_kind_overrides(args.kind_min_evidence, int)

    patterns_built: list[dict] = []
    promoted: list[dict] = []

    for candidate_path in sorted((root / "INBOX").glob("*.md")):
        meta, body = read_markdown(candidate_path)
        kind = str(meta.get("strategy_kind", "other")).strip() or "other"
        score = float(meta.get("score", 0.0))
        pattern_threshold = float(threshold_for(kind, pattern_thresholds, args.pattern_threshold))
        if score < pattern_threshold:
            continue

        title = first_heading(body) or body_summary(body) or "Strategy Pattern"
        pattern_path = root / "PATTERNS" / kind / pattern_filename(meta, title)
        pattern_meta = update_pattern(pattern_path, meta, body)
        patterns_built.append(
            {
                "candidate_id": meta.get("candidate_id"),
                "pattern_id": pattern_meta["pattern_id"],
                "path": str(pattern_path),
                "kind": kind,
                "pattern_threshold": pattern_threshold,
                "average_score": pattern_meta["average_score"],
                "evidence_count": pattern_meta["evidence_count"],
            }
        )

        promote_threshold = float(threshold_for(kind, promote_thresholds, args.promote_threshold))
        min_evidence = int(threshold_for(kind, min_evidence_thresholds, args.min_evidence))
        if pattern_meta["average_score"] < promote_threshold or pattern_meta["evidence_count"] < min_evidence:
            continue

        promoted_path = root / "PROMOTED" / kind / pattern_path.name
        _, pattern_body = read_markdown(pattern_path)
        promoted_meta = promote_pattern(promoted_path, pattern_meta, pattern_body)
        promoted.append(
            {
                "pattern_id": pattern_meta["pattern_id"],
                "promoted_id": promoted_meta["promoted_id"],
                "path": str(promoted_path),
                "kind": kind,
                "promote_threshold": promote_threshold,
                "min_evidence": min_evidence,
                "average_score": promoted_meta["average_score"],
                "evidence_count": promoted_meta["evidence_count"],
            }
        )

    ledger = {
        "updated_at": utc_now(),
        "pattern_threshold": args.pattern_threshold,
        "promote_threshold": args.promote_threshold,
        "min_evidence": args.min_evidence,
        "kind_pattern_thresholds": pattern_thresholds,
        "kind_promote_thresholds": promote_thresholds,
        "kind_min_evidence": min_evidence_thresholds,
        "patterns_built": patterns_built,
        "promoted": promoted,
    }
    (root / "INDEX" / "promotion-ledger.json").write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(ledger, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
