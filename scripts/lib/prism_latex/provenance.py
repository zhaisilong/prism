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


# Any absolute path: POSIX (/Volumes/..., /mnt/..., any root), Windows drive (D:\\ or D:/) and UNC (\\\\host\\share).
_ABS_PATH = re.compile(
    r"(?<![\w.~<>/\\-])(?:/(?:[^\s'\"():,;<>|*?]+/)*[^\s'\"():,;<>|*?/]+/?"
    r"|[A-Za-z]:[\\/][^\s'\"():,;<>|*?]*"
    r"|\\\\[^\s'\"():,;<>|*?]+)"
)


def scrub_paths(text: str, root: Path | None = None) -> str:
    """Allow-list scrubbing: only ``<project>``-relative and ``~`` forms survive.

    The project root becomes ``<project>``, the home directory ``~``, and every other
    absolute path (external volumes, /mnt, drive letters, UNC) keeps only its file name.
    """
    for base, label in ((root, "<project>"), (Path.home(), "~")):
        if base is None or str(base) in ("", "/"):
            continue
        for variant in {str(base), str(base.resolve())}:
            text = text.replace(variant, label)

    def _basename(match: re.Match) -> str:
        name = re.split(r"[\\/]", match.group(0).rstrip("\\/"))[-1]
        return f"<path>/{name}" if name else "<path>"

    return _ABS_PATH.sub(_basename, text)


def recorded_inputs(fls_path: Path, root: Path) -> list[Path]:
    """Return project files that the compiler actually read, from a ``-recorder`` ``.fls`` file."""
    if not fls_path.is_file():
        return []
    root = root.resolve()
    found: list[Path] = []
    for line in fls_path.read_text(encoding="utf-8", errors="replace").splitlines():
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
    return found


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
            records[name] = {"sha256": sha256_file(Path(found))}  # file name only: no local paths
    return records


def collect_build_info(
    *, workflow: str, engine: str, inputs: Iterable[Path], root: Path | None = None,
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
        "engine": {"name": engine, "version": _first_line([engine, "--version"])},
        "latexmk": _first_line(["latexmk", "--version"]),
        "bibtex": _first_line(["bibtex", "--version"]),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "fonts": _font_records(engine),
        "sources": sources,
        "warnings": [scrub_paths(str(w), root) for w in list(warnings)[:30]],
    }


def write_build_info(path: Path, info: dict) -> Path:
    path.write_text(json.dumps(info, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path
