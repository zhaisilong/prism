#!/usr/bin/env python3.13
"""Check or explicitly regenerate the template table and count blocks from the catalog."""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True  # --check must not create repository caches.
sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
from prism_latex.catalog import CATALOG


ROOT = Path(__file__).resolve().parents[1]


def ordered_templates(catalog):
    return sorted(catalog.templates.values(),
                  key=lambda item: (item.publisher is None, (item.publisher or "").casefold(),
                                    item.venue.casefold(), item.alias))


LANGUAGES = {
    "en": {
        "suffix": "",
        "header": "| ID | Journal / purpose | Publisher | Article types |",
        "generic": "Generic",
        "default": " (default)",
        "separator": ", ",
        "count": "- **{count} offline templates** covering chemistry, bioinformatics and multidisciplinary "
                 "journals, grouped by publisher; available article types are listed in the catalog, and all "
                 "template assets ship with the repository.",
    },
    "zh-CN": {
        "suffix": ".zh-CN",
        "header": "| 标识 | 期刊 / 用途 | 出版社 | 稿型 |",
        "generic": "通用",
        "default": "（默认）",
        "separator": "、",
        "count": "- **{count} 套离线模板**：覆盖化学、生物信息学与综合期刊，按出版社分组查询；可选稿型由目录统一列出，模板资源随仓库提供。",
    },
}


def article_types(item, language: str = "en") -> str:
    strings = LANGUAGES[language]
    if not item.article_types:
        return f"`{item.article_type}`"
    return strings["separator"].join(f"`{kind}`" + (strings["default"] if kind == item.article_type else "")
                                     for kind in item.article_types)


def guide_link(item, suffix: str) -> str:
    path = Path(item.guide_path).relative_to("docs")
    return path.with_name(path.stem + suffix + path.suffix).as_posix()


def generated_blocks(catalog):
    """Generate declarations only; submission guidance remains hand maintained.

    English is the primary language; each page has a Simplified Chinese sibling (``*.zh-CN.md``).
    """
    templates = ordered_templates(catalog)
    blocks = {}
    for language, strings in LANGUAGES.items():
        suffix = strings["suffix"]
        overview = [strings["header"], "| --- | --- | --- | --- |"]
        for item in templates:
            overview.append(f"| [`{item.alias}`]({guide_link(item, suffix)}) | {item.venue} | "
                            f"{item.publisher or strings['generic']} | {article_types(item, language)} |")
        blocks[f"README{suffix}.md"] = {"template-count": strings["count"].format(count=len(templates))}
        blocks[f"docs/templates{suffix}.md"] = {"template-catalog": "\n".join(overview)}
    return blocks


def replace_block(text: str, name: str, body: str) -> str:
    start, end = f"<!-- prism:{name}:start -->", f"<!-- prism:{name}:end -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"Expected one start/end marker for {name}.")
    pattern = re.compile(re.escape(start) + r"\n.*?\n?" + re.escape(end), re.S)
    result, count = pattern.subn(lambda _: start + "\n" + body + "\n" + end, text)
    if count != 1:
        raise ValueError(f"Invalid marker order for {name}.")
    return result


def synchronize(repository: Path = ROOT, *, write: bool = False, catalog=CATALOG):
    """Return relative paths with drift; validate every marker before writing."""
    changes = {}
    for relative, blocks in generated_blocks(catalog).items():
        path = repository / relative
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
            raise ValueError("Documentation paths must not contain symbolic links.")
        original = path.read_text(encoding="utf-8")
        updated = original
        for name, body in blocks.items():
            updated = replace_block(updated, name, body)
        if updated != original:
            changes[relative] = updated
    if write:
        for relative, content in changes.items():
            (repository / relative).write_text(content, encoding="utf-8")
    return tuple(changes)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Report drift without changing files (default)")
    mode.add_argument("--write", action="store_true", help="Regenerate only the marked catalog/count blocks")
    args = parser.parse_args(argv)
    try:
        changed = synchronize(write=args.write)
    except (OSError, ValueError) as exc:
        print(f"Could not synchronize template docs: {exc}", file=sys.stderr)
        return 1
    if changed:
        print(("Updated: " if args.write else "Template documentation drift: ") + ", ".join(changed))
        return 0 if args.write else 1
    print("Template documentation is current.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
