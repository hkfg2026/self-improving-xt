#!/usr/bin/env python3

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIRS = ("INBOX", "PATTERNS", "PROMOTED", "INDEX")
STRATEGY_KINDS = (
    "routing",
    "retrieval",
    "compaction",
    "planning",
    "anti-patterns",
    "handoff",
    "other",
)

DEFAULT_RULES = """# SELF-IMPROVE RULES

- 只沉淀可复用的流程策略、检索偏好、压缩规则和反模式。
- 不直接修改 CORE/SOUL.md、CORE/MEMORY.md 或永久人格边界文件。
- 不把单轮原始对话直接当作长期经验。
- 高风险场景必须经过显式审核后再晋升。
"""


def ensure_root(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    for name in ROOT_DIRS:
        (root / name).mkdir(parents=True, exist_ok=True)
    rules = root / "RULES.md"
    if not rules.exists():
        rules.write_text(DEFAULT_RULES, encoding="utf-8")
    return root


def ensure_kind_dirs(root: Path) -> None:
    for parent in ("PATTERNS", "PROMOTED"):
        for kind in STRATEGY_KINDS:
            (root / parent / kind).mkdir(parents=True, exist_ok=True)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def filename_stamp(value: str) -> str:
    return value.replace(":", "-").replace(".", "-")


def compact_timestamp(value: str) -> str:
    return (
        value.replace("-", "")
        .replace(":", "")
        .replace(".", "")
        .replace("T", "_")
        .replace("Z", "")
    )


def slugify(value: str, default: str = "untitled") -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or default


def normalize_consumer(value: str) -> str:
    text = str(value).strip()
    if text.startswith("tag:"):
        text = text.split(":", 1)[1]
    return slugify(text, "unknown")


def as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value).strip()
    if not text:
        return []
    return [text]


def unique_sorted(values: list[str]) -> list[str]:
    return sorted({value for value in values if value})


def normalize_scope(value: Any) -> dict[str, str]:
    if not isinstance(value, dict):
        return {"level": "workspace", "value": ""}
    level = slugify(str(value.get("level", "workspace")), "workspace")
    scope_value = str(value.get("value", "")).strip()
    return {"level": level, "value": scope_value}


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return default


def safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def parse_scalar(value: str) -> Any:
    text = value.strip()
    if not text:
        return ""
    if text.startswith('"') and text.endswith('"'):
        return json.loads(text)
    if text.startswith("'") and text.endswith("'"):
        return text[1:-1]
    if text.lower() == "true":
        return True
    if text.lower() == "false":
        return False
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if re.fullmatch(r"-?\d+\.\d+", text):
        return float(text)
    return text


def split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    if not text.startswith("---\n"):
        return {}, text

    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text

    raw_frontmatter = text[4:end]
    body = text[end + 5 :]
    return parse_frontmatter(raw_frontmatter), body.lstrip("\n")


def parse_frontmatter(raw: str) -> dict[str, Any]:
    root: dict[str, Any] = {}
    stack: list[tuple[int, Any]] = [(-1, root)]
    lines = raw.splitlines()

    for index, line in enumerate(lines):
        if not line.strip() or line.lstrip().startswith("#"):
            continue

        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()

        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()

        parent = stack[-1][1]
        next_line = ""
        next_indent = -1
        for future in lines[index + 1 :]:
            if future.strip():
                next_line = future.strip()
                next_indent = len(future) - len(future.lstrip(" "))
                break

        if stripped.startswith("- "):
            if isinstance(parent, list):
                parent.append(parse_scalar(stripped[2:]))
            continue

        if ":" not in stripped or not isinstance(parent, dict):
            continue

        key, rest = stripped.split(":", 1)
        key = key.strip()
        rest = rest.strip()

        if rest:
            parent[key] = parse_scalar(rest)
            continue

        container: Any
        if next_line.startswith("- ") and next_indent > indent:
            container = []
        else:
            container = {}
        parent[key] = container
        stack.append((indent, container))

    return root


def render_frontmatter(data: dict[str, Any], indent: int = 0) -> str:
    lines: list[str] = []
    prefix = " " * indent

    for key, value in data.items():
        if value is None:
            continue
        if isinstance(value, dict):
            lines.append(f"{prefix}{key}:")
            lines.append(render_frontmatter(value, indent + 2))
            continue
        if isinstance(value, list):
            lines.append(f"{prefix}{key}:")
            for item in value:
                lines.append(f"{prefix}  - {render_scalar(item)}")
            continue
        lines.append(f"{prefix}{key}: {render_scalar(value)}")

    return "\n".join(line for line in lines if line)


def render_scalar(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    return json.dumps(str(value), ensure_ascii=False)


def read_markdown(path: Path) -> tuple[dict[str, Any], str]:
    return split_frontmatter(path.read_text(encoding="utf-8"))


def write_markdown(path: Path, metadata: dict[str, Any], body: str) -> None:
    frontmatter = render_frontmatter(metadata)
    content = f"---\n{frontmatter}\n---\n\n{body.rstrip()}\n"
    path.write_text(content, encoding="utf-8")


def first_heading(body: str) -> str:
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return ""


def section_lines(body: str, heading: str) -> list[str]:
    target = heading.strip().lower()
    lines = body.splitlines()
    collecting = False
    collected: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## "):
            current = stripped[3:].strip().lower()
            if collecting and current != target:
                break
            collecting = current == target
            continue
        if collecting and stripped:
            collected.append(stripped)

    return collected


def body_summary(body: str) -> str:
    lines = body.splitlines()
    started = False
    collected: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("# "):
            started = True
            continue
        if not started:
            continue
        if stripped.startswith("## "):
            break
        if stripped:
            collected.append(stripped)

    return " ".join(collected).strip()
