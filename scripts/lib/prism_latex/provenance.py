"""构建溯源：记录一次构建所用的引擎、TeX Live、字体与输入文件哈希。

几个月后更换 TeX Live 或字体，同一份源码可能排版不同。每次成功构建都会
在 PDF 旁生成 ``<名称>.build-info.json``，便于还原当时的环境。
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Iterable

from .build_support import CJK_FONTS, LATIN_FONTS, project_version

BUILD_INFO_SCHEMA = 1


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _first_line(command: list[str]) -> str | None:
    """返回命令输出的首行；命令缺失或失败时返回 None。"""
    if not shutil.which(command[0]):
        return None
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, check=False, timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    lines = (result.stdout or result.stderr).strip().splitlines()
    return lines[0].strip() if result.returncode == 0 and lines else None


def _font_records(engine: str) -> dict[str, dict[str, str]]:
    kpsewhich = shutil.which("kpsewhich")
    if not kpsewhich or engine == "pdflatex":
        return {}
    records: dict[str, dict[str, str]] = {}
    for name in (*LATIN_FONTS, *CJK_FONTS):
        try:
            result = subprocess.run(
                [kpsewhich, name], capture_output=True, text=True, check=False, timeout=15,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        found = result.stdout.strip() if result.returncode == 0 else ""
        if found and Path(found).is_file():
            records[name] = {"path": found, "sha256": sha256_file(Path(found))}
    return records


def collect_build_info(
    *, workflow: str, engine: str, inputs: Iterable[Path], root: Path | None = None,
    strict: bool = False, warnings: Iterable[str] = (),
) -> dict:
    """汇总构建环境。``inputs`` 记录相对 ``root`` 的路径与 SHA-256。"""
    sources = {}
    for path in sorted({Path(item).resolve() for item in inputs}):
        if not path.is_file():
            continue
        key = path.relative_to(root.resolve()).as_posix() if root and root.resolve() in path.parents else path.name
        sources[key] = sha256_file(path)
    return {
        "schema_version": BUILD_INFO_SCHEMA,
        "prism_version": project_version(),
        "workflow": workflow,
        "built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "strict": strict,
        "engine": {"name": engine, "version": _first_line([engine, "--version"])},
        "latexmk": _first_line(["latexmk", "--version"]),
        "bibtex": _first_line(["bibtex", "--version"]),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "fonts": _font_records(engine),
        "sources": sources,
        "warnings": list(warnings)[:30],
    }


def write_build_info(path: Path, info: dict) -> Path:
    path.write_text(json.dumps(info, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path
