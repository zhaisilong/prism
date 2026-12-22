"""Build provenance: engine, TeX Live, fonts, and input-file hashes for one build.

After TeX Live or the fonts change, the same source can typeset differently.
Every successful build writes ``<name>.build-info.json`` beside the PDF so the
environment can be reconstructed later.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import platform
import re
import shutil
import subprocess
import zlib
from pathlib import Path
from typing import Iterable

from .build_support import find_tex_files, project_version

BUILD_INFO_SCHEMA = 1


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _first_line(command: list[str]) -> str | None:
    """Return the first output line of a command, or None if it is missing or fails."""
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


# Warning text is never stored: it can contain arbitrary local paths (including names with spaces),
# which no pattern can scrub reliably. Only categories and counts are shareable; the full warnings
# are printed to stderr at build time and kept in the local failure log on failure.
WARNING_CATEGORIES = (
    ("overfull_hbox", re.compile(r"Overfull \\hbox")),
    ("undefined_reference", re.compile(r"undefined (?:references|citations?)|Reference .* undefined|Citation .* undefined", re.I)),
    ("image", re.compile(r"^Image not embedded: ")),
    ("font", re.compile(r"font", re.I)),
    ("package", re.compile(r"Package .+ Warning:")),
    ("latex", re.compile(r"LaTeX Warning:")),
)


def summarize_warnings(warnings: Iterable[str]) -> dict:
    """Return ``{"count": n, "categories": {name: n}}`` without any warning text."""
    categories: dict[str, int] = {}
    total = 0
    for line in warnings:
        total += 1
        name = next((key for key, pattern in WARNING_CATEGORIES if pattern.search(str(line))), "other")
        categories[name] = categories.get(name, 0) + 1
    return {"count": total, "categories": dict(sorted(categories.items()))}


def _tool_line(value: str | None) -> str | None:
    """Tool version lines are kept, except tokens that look like absolute paths."""
    if value is None:
        return None
    return re.sub(r"(?:(?<=[\s(\[\"'=,])|^)(?:~|/|[A-Za-z]:[\\/])[^\s)\]\"',]*", "<path>", value)


def recorded_inputs(fls_path: Path, root: Path) -> list[Path]:
    """Read TeX recorder inputs and the separate BibTeX dependency records."""

    root = root.resolve()
    found: list[Path] = []
    def lines(suffix):
        path = fls_path.with_suffix(suffix)
        return path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else ()

    for line in lines(".fls"):
        if not line.startswith("INPUT "):
            continue
        candidate = Path(line[6:].strip())
        if not candidate.is_absolute():
            candidate = root / candidate
        try:
            candidate = candidate.resolve()
        except OSError:
            continue
        if root in candidate.parents and candidate.is_file():
            found.append(candidate)
    # BibTeX runs separately from TeX and its inputs rarely appear in .fls.
    dependencies = []
    for line in lines(".fdb_latexmk"):
        match = re.match(r'^\s+"([^"]+\.(?:bib|bst))"\s', line, re.I)
        if match:
            dependencies.append(match[1])
    for line in lines(".blg"):
        match = re.match(r"^(?:Database file #\d+|The style file): (.+\.(?:bib|bst))$", line)
        if match and not any(Path(dep).name == Path(match[1]).name for dep in dependencies):
            dependencies.append(match[1])
    for item in dependencies:
        candidate = (root / item).resolve()
        if candidate.is_file() and (candidate.is_relative_to(root) or not candidate.is_relative_to(fls_path.parent.resolve())):
            found.append(candidate)
    return list(dict.fromkeys(found))


OBJECT_STREAM = re.compile(rb"/Type\s*/ObjStm\b.*?\bstream\r?\n(.*?)endstream", re.S)
BASE_FONT = re.compile(rb"/BaseFont\s*/(?:[A-Z]{6}\+)?([A-Za-z0-9][\w.+-]*)")


def pdf_font_names(pdf: Path) -> list[str]:
    """Return the PostScript names of the fonts in a PDF, without subset and encoding tags."""
    data = pdf.read_bytes()
    parts = [data]
    for stream in OBJECT_STREAM.findall(data):
        try:
            parts.append(zlib.decompressobj().decompress(stream))
        except zlib.error:
            continue
    names = {re.sub(r"-Identity-[HV]$", "", name.decode("ascii")) for part in parts for name in BASE_FONT.findall(part)}
    return sorted(names)


def _font_records(pdf: Path) -> dict:
    """Hash the font files behind a PDF. Names are recorded only when TeX finds the file."""
    candidates = {
        name: [stem + suffix for suffix in (".otf", ".ttf", ".pfb") for stem in dict.fromkeys((name, name.lower()))]
        for name in pdf_font_names(pdf)
    }
    paths = find_tex_files(file for files in candidates.values() for file in files)
    records, unresolved = {}, 0
    for files in candidates.values():
        file = next((file for file in files if file in paths), None)
        if file:
            records[file] = {"sha256": sha256_file(Path(paths[file]))}  # file name only: no local paths
        else:
            unresolved += 1
    return {"fonts": records, "fonts_unresolved": unresolved}


def collect_build_info(
    *, workflow: str, engine: str, pdf: Path, inputs: Iterable[Path], root: Path | None = None,
    strict: bool = False, warnings: Iterable[str] = (),
) -> dict:
    """Collect the build environment; ``inputs`` are recorded as paths relative to ``root`` with SHA-256."""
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
        "engine": {"name": engine, "version": _tool_line(_first_line([engine, "--version"]))},
        "latexmk": _tool_line(_first_line(["latexmk", "--version"])),
        "bibtex": _tool_line(_first_line(["bibtex", "--version"])),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "pdf_sha256": sha256_file(pdf),
        **_font_records(pdf),
        "sources": sources,
        "warnings": summarize_warnings(warnings),
    }


def write_build_info(path: Path, info: dict) -> Path:
    path.write_text(json.dumps(info, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path
