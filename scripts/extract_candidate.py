#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path

from common import (
    compact_timestamp,
    ensure_kind_dirs,
    ensure_root,
    filename_stamp,
    normalize_consumer,
    normalize_scope,
    safe_float,
    safe_int,
    slugify,
    unique_sorted,
    utc_now,
    write_markdown,
)


def build_body(payload: dict) -> str:
    title = str(payload.get("title") or "Candidate Strategy").strip()
    summary = str(payload.get("summary") or "").strip()
    why_items = [str(item).strip() for item in payload.get("why_it_worked", []) if str(item).strip()]
    anti_items = [str(item).strip() for item in payload.get("anti_case", []) if str(item).strip()]
    evidence_items = [str(item).strip() for item in payload.get("evidence", []) if str(item).strip()]

    sections = [f"# {title}", "", summary]

    if why_items:
        sections.extend(["", "## Why It Worked"])
        sections.extend(f"- {item}" for item in why_items)

    if anti_items:
        sections.extend(["", "## Anti-Case"])
        sections.extend(f"- {item}" for item in anti_items)

    if evidence_items:
        sections.extend(["", "## Evidence"])
        sections.extend(f"- {item}" for item in evidence_items)

    return "\n".join(sections).strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Create one strategy candidate markdown file in SELF-IMPROVE/INBOX.")
    parser.add_argument("--root", required=True, help="Path to the SELF-IMPROVE root.")
    parser.add_argument("--input", required=True, help="Path to the JSON payload file.")
    args = parser.parse_args()

    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))

    for field in ("producer_agent", "task_type", "strategy_kind", "summary"):
        if not str(payload.get(field, "")).strip():
            raise SystemExit(f"missing required field: {field}")

    root = ensure_root(Path(args.root).resolve())
    ensure_kind_dirs(root)

    created_at = str(payload.get("created_at") or utc_now())
    title = str(payload.get("title") or payload["summary"]).strip()
    slug = slugify(title)
    candidate_id = str(payload.get("candidate_id") or f"si_{compact_timestamp(created_at)}_{slug}")
    consumers = unique_sorted([normalize_consumer(item) for item in payload.get("consumers", [])])
    evidence = [str(item).strip() for item in payload.get("evidence", []) if str(item).strip()]
    evidence_count = safe_int(payload.get("evidence_count"), len(evidence) or 1)

    metadata = {
        "candidate_id": candidate_id,
        "created_at": created_at,
        "producer_agent": str(payload["producer_agent"]).strip(),
        "task_type": str(payload["task_type"]).strip(),
        "strategy_kind": slugify(str(payload["strategy_kind"]).strip(), "other"),
        "scope": normalize_scope(payload.get("scope")),
        "consumers": consumers,
        "score": safe_float(payload.get("score"), 0.0),
        "status": str(payload.get("status") or "candidate").strip(),
        "evidence_count": evidence_count,
    }

    path = root / "INBOX" / f"{filename_stamp(created_at)}__{candidate_id}.md"
    write_markdown(path, metadata, build_body(payload))

    result = {
        "candidate_id": candidate_id,
        "path": str(path),
        "strategy_kind": metadata["strategy_kind"],
        "score": metadata["score"],
        "evidence_count": evidence_count,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
