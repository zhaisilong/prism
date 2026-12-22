"""Dates and titles of ordinary notes."""
from __future__ import annotations
import datetime as dt
import re
from pathlib import Path

from .markdown import FENCE, MARKDOWN_HEADING, fence_end


def format_timestamp(timestamp: float) -> str:
    return dt.date.fromtimestamp(timestamp).isoformat()


def file_created_date(path: Path) -> str:
    stat = path.stat()
    birthtime = getattr(stat, "st_birthtime", stat.st_ctime)
    return format_timestamp(birthtime)


def file_updated_date(path: Path) -> str:
    return format_timestamp(path.stat().st_mtime)


def parse_date_line(line: str) -> tuple[str, str] | None:
    raw = line.strip()
    match = re.match(
        r"^(?:[-*]\s*)?(创建日期|创建时间|created|created date|更新日期|更新时间|updated|updated date)\s*[:：]\s*(.+?)\s*$",
        raw,
        flags=re.IGNORECASE,
    )
    if not match:
        return None
    label = match.group(1).lower()
    kind = "created" if label in {"创建日期", "创建时间", "created", "created date"} else "updated"
    value = match.group(2).strip()
    date_match = re.search(r"\d{4}-\d{1,2}-\d{1,2}", value)
    if date_match:
        value = date_match.group(0)
    return kind, value


def extract_note_dates(text: str) -> tuple[str, str, str]:
    created = ""
    updated = ""
    kept_lines: list[str] = []
    for line in text.splitlines():
        parsed = parse_date_line(line)
        if parsed:
            kind, value = parsed
            if kind == "created" and not created:
                created = value
            elif kind == "updated" and not updated:
                updated = value
            continue
        kept_lines.append(line)
    return created, updated, "\n".join(kept_lines)


def split_title(path: Path, text: str, override: str | None) -> tuple[str, str]:
    """Return the title and the body; a first-level heading used as title leaves the body."""
    if override:
        return override, text
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        if FENCE.match(lines[index]):
            index = fence_end(lines, index)[0]
            continue
        heading = MARKDOWN_HEADING.match(lines[index])
        if heading and heading[1] == "#":
            return heading[2], "\n".join(lines[:index] + lines[index + 1:])
        index += 1
    stem = path.stem.replace("_", " ").replace("-", " ").strip()
    return stem.upper() if stem.isalpha() and len(stem) <= 4 else stem.title(), text
