#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path

from common import body_summary, ensure_kind_dirs, ensure_root, first_heading, read_markdown, utc_now


def status_from_path(root: Path, path: Path, meta: dict) -> str:
    explicit = str(meta.get("status", "")).strip()
    if explicit:
        return explicit
    rel = path.relative_to(root)
    return rel.parts[0].lower()


def file_id(meta: dict, title: str, path: Path) -> str:
    for key in ("promoted_id", "pattern_id", "candidate_id"):
        value = str(meta.get(key, "")).strip()
        if value:
            return value
    return path.stem or title


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a JSON catalog from SELF-IMPROVE markdown files.")
    parser.add_argument("--root", required=True, help="Path to the SELF-IMPROVE root.")
    args = parser.parse_args()

    root = ensure_root(Path(args.root).resolve())
    ensure_kind_dirs(root)

    entries: list[dict] = []
    for folder in ("INBOX", "PATTERNS", "PROMOTED"):
        for path in sorted((root / folder).rglob("*.md")):
            meta, body = read_markdown(path)
            title = first_heading(body) or body_summary(body) or path.stem
            scope = meta.get("scope", {}) if isinstance(meta.get("scope"), dict) else {}
            entry = {
                "id": file_id(meta, title, path),
                "title": title,
                "status": status_from_path(root, path, meta),
                "path": str(path.relative_to(root)),
                "strategy_kind": str(meta.get("strategy_kind", "")),
                "task_type": str(meta.get("task_type", "")),
                "scope_level": str(scope.get("level", "")),
                "scope_value": str(scope.get("value", "")),
                "producer_agent": str(meta.get("producer_agent", "")),
                "consumers": meta.get("consumers", []) if isinstance(meta.get("consumers"), list) else [],
                "score": meta.get("average_score", meta.get("score", 0.0)),
                "evidence_count": int(meta.get("evidence_count", 0) or 0),
            }
            if isinstance(meta.get("source_candidates"), list):
                entry["linked_evidence"] = meta["source_candidates"]
            entries.append(entry)

    catalog = {
        "updated_at": utc_now(),
        "count": len(entries),
        "items": entries,
    }
    (root / "INDEX" / "strategy-catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"updated_at": catalog["updated_at"], "count": catalog["count"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
