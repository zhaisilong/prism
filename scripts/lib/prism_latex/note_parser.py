"""Dates and titles of ordinary notes."""
from __future__ import annotations
import datetime as dt
import re
from pathlib import Path

from .markdown import FENCE, MARKDOWN_HEADING, RULE, fence_end


def format_timestamp(timestamp: float) -> str:
    return dt.date.fromtimestamp(timestamp).isoformat()


def file_created_date(path: Path) -> str:
    stat = path.stat()
    birthtime = getattr(stat, "st_birthtime", stat.st_ctime)
    return format_timestamp(birthtime)


def file_updated_date(path: Path) -> str:
    return format_timestamp(path.stat().st_mtime)


DATE_LINE = re.compile(
    r"^\s*(?:[-*]\s*)?(?:(?P<created>创建日期|创建时间|created(?: date)?)|更新日期|更新时间|updated(?: date)?)\s*[:：]\s*(?P<value>.+?)\s*$",
    re.IGNORECASE,
)
DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%Y年%m月%d日",
                "%d %B %Y", "%d %b %Y", "%B %d, %Y", "%b %d, %Y")
CLOCK = re.compile(r"[T\s]+\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?\s*(?:Z|[+-]\d{2}:?\d{2})?$")
METADATA_LINE = re.compile(r"^\s*(?:[-*]\s*)?[^:：]{1,40}[:：]\s*\S")


def parse_date_line(line: str) -> tuple[str, str] | None:
    """Read a labelled calendar date; any other value is ordinary text."""
    match = DATE_LINE.match(line)
    if not match:
        return None
    value = CLOCK.sub("", match["value"])
    for pattern in DATE_FORMATS:
        try:
            dt.datetime.strptime(value, pattern)
        except ValueError:
            continue
        return "created" if match["created"] else "updated", value
    return None


def extract_note_dates(text: str) -> tuple[str, str, str]:
    """Take dates from the leading metadata block; every line that is not used stays in the body."""
    dates = {"created": "", "updated": ""}
    lines = text.splitlines()
    kept: list[str] = []
    titled = False
    for index, line in enumerate(lines):
        parsed = parse_date_line(line)
        if parsed and not dates[parsed[0]]:
            dates[parsed[0]] = parsed[1]
            continue
        title = not titled and line.startswith("# ")
        titled = titled or title
        if line.strip() and not (title or RULE.fullmatch(line) or METADATA_LINE.match(line)):
            kept.extend(lines[index:])
            break
        kept.append(line)
    return dates["created"], dates["updated"], "\n".join(kept)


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
