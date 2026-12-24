#!/usr/bin/env python3.13
"""Shared dependency, font, and build helpers for Prism workflows.

Compilation is English-based (TeX Gyre fonts, English templates); Chinese is
layered on with xeCJK or luatexja, so switching a manuscript from Chinese to
English needs no structural change.
"""

from __future__ import annotations

import datetime as dt
import re
import shutil
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path


ENGINES = ("xelatex", "lualatex")
SUPPORTED_ENGINES = (*ENGINES, "pdflatex")
COMMON_PACKAGES = (
    "geometry.sty", "fontspec.sty", "microtype.sty", "parskip.sty",
    "xcolor.sty", "hyperref.sty", "array.sty",
)
LATIN_FONTS = tuple(
    f"texgyre{family}-{style}.otf"
    for family in ("termes", "heros", "cursor")
    for style in ("regular", "bold", "italic", "bolditalic")
)
CJK_FONTS = (
    "FandolSong-Regular.otf", "FandolSong-Bold.otf",
    "FandolHei-Regular.otf", "FandolHei-Bold.otf", "FandolFang-Regular.otf",
)
# Largest overfull hbox (pt) tolerated in strict mode. The Elsevier class itself
# overruns by 2.6 pt in TeX Live 2023, which is invisible on the page.
DEFAULT_OVERFULL_LIMIT = 3.0
STRICT_PATTERNS = (
    re.compile(r"Missing character:"),
    re.compile(r"(?:Citation|Reference) .+ undefined", re.IGNORECASE),
    re.compile(r"There were undefined (?:references|citations)", re.IGNORECASE),
)
SUMMARY_PATTERNS = STRICT_PATTERNS + (
    re.compile(r"Overfull \\hbox"),
    re.compile(r"LaTeX Warning:"),
    re.compile(r"Package .+ Warning:"),
)


def project_version() -> str:
    path = Path(__file__).resolve().parents[3] / "VERSION"
    try:
        version = path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise SystemExit(f"Cannot read Prism version: {path}: {exc}") from exc
    number = r"(?:0|[1-9][0-9]*)"
    tag, _, date = version.partition(" ")
    if not re.fullmatch(rf"v{number}\.{number}\.{number}", tag) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}", date
    ):
        raise SystemExit(f"Invalid Prism version in {path}: expected vX.Y.Z YYYY-MM-DD.")
    try:
        dt.date.fromisoformat(date)
    except ValueError as exc:
        raise SystemExit(f"Invalid calendar date in Prism version: {version}") from exc
    return version


def choose_engine(requested: str) -> str:
    if requested != "auto":
        if requested not in SUPPORTED_ENGINES:
            raise SystemExit(f"Unsupported engine: {requested}")
        if not shutil.which(requested):
            raise SystemExit(f"{requested} was not found on PATH.")
        return requested
    for engine in ENGINES:
        if shutil.which(engine):
            return engine
    raise SystemExit("Neither xelatex nor lualatex was found on PATH.")


def find_tex_files(names: Iterable[str]) -> dict[str, str]:
    """Map the names that TeX can find to their paths with a single kpsewhich call."""
    kpsewhich, names = shutil.which("kpsewhich"), tuple(names)
    if not kpsewhich or not names:
        return {}
    result = subprocess.run([kpsewhich, *names], capture_output=True, text=True, check=False)
    found = {Path(line).name: line for line in result.stdout.splitlines() if line.strip()}
    return {name: found[name] for name in names if name in found}


def dependency_report(
    engine: str, packages: tuple[str, ...], *,
    include_latin_fonts: bool = True, include_cjk: bool = True,
) -> tuple[bool, list[str]]:
    if engine not in ("auto", *SUPPORTED_ENGINES):
        raise SystemExit(f"Unsupported engine: {engine}")
    available_engines = {name: shutil.which(name) for name in SUPPORTED_ENGINES}
    selected = (
        next((name for name in ENGINES if available_engines[name]), None)
        if engine == "auto" else engine
    )
    rows = [f"engine: {selected or 'MISSING (xelatex or lualatex)'}"]
    ok = bool(selected and available_engines[selected])
    commands = ("python3.13", "latexmk", selected) if selected else ("python3.13", "latexmk", *ENGINES)
    for command in commands:
        path = sys.executable if command == "python3.13" else shutil.which(command)
        rows.append(f"{command}: {path or 'MISSING'}")
        ok = ok and bool(path)
    kpsewhich = shutil.which("kpsewhich")
    rows.append(f"kpsewhich: {kpsewhich or 'MISSING'}")
    ok = ok and bool(kpsewhich)
    cjk_packages = () if selected == "pdflatex" or not include_cjk else (
        ("xeCJK.sty",) if selected == "xelatex"
        else ("luatexja-fontspec.sty",) if selected == "lualatex"
        else ("xeCJK.sty", "luatexja-fontspec.sty")
    )
    common = tuple(resource for resource in COMMON_PACKAGES if resource != "fontspec.sty") if selected == "pdflatex" else COMMON_PACKAGES
    fonts = () if selected == "pdflatex" else (
        *(LATIN_FONTS if include_latin_fonts else ()),
        *(CJK_FONTS if include_cjk else ()),
    )
    resources = tuple(dict.fromkeys((*common, *packages, *cjk_packages, *fonts)))
    paths = find_tex_files(resources)
    for resource in resources:
        found = paths.get(resource)
        rows.append(f"{resource}: {found or 'MISSING'}")
        ok = ok and bool(found)
    return ok, rows


def font_setup(engine: str, cjk: bool) -> str:
    latin = "\n".join(
        [
            r"\setmainfont{texgyretermes-regular.otf}[BoldFont=texgyretermes-bold.otf,ItalicFont=texgyretermes-italic.otf,BoldItalicFont=texgyretermes-bolditalic.otf]",
            r"\setsansfont{texgyreheros-regular.otf}[BoldFont=texgyreheros-bold.otf,ItalicFont=texgyreheros-italic.otf,BoldItalicFont=texgyreheros-bolditalic.otf]",
            r"\setmonofont{texgyrecursor-regular.otf}[BoldFont=texgyrecursor-bold.otf,ItalicFont=texgyrecursor-italic.otf,BoldItalicFont=texgyrecursor-bolditalic.otf]",
        ]
    )
    if not cjk:
        return latin
    if engine == "xelatex":
        return "\n".join(
            [
                latin,
                r"\usepackage{xeCJK}",
                r"\setCJKmainfont{FandolSong-Regular.otf}[BoldFont=FandolSong-Bold.otf]",
                r"\setCJKsansfont{FandolHei-Regular.otf}[BoldFont=FandolHei-Bold.otf]",
                r"\setCJKmonofont{FandolFang-Regular.otf}",
                r'\XeTeXlinebreaklocale "zh"',
                r"\XeTeXlinebreakskip=0pt plus 1pt",
            ]
        )
    return "\n".join(
        [
            latin,
            r"\usepackage{luatexja-fontspec}",
            r"\setmainjfont{FandolSong-Regular.otf}[BoldFont=FandolSong-Bold.otf]",
            r"\setsansjfont{FandolHei-Regular.otf}[BoldFont=FandolHei-Bold.otf]",
            r"\setmonojfont{FandolFang-Regular.otf}",
        ]
    )


def ignored_rc_files(project: Path) -> list[str]:
    """Report latexmk rc files in a project, because builds run with ``-norc``."""
    return [f"{name} is ignored: it can run arbitrary commands. Set the engine in prism.toml instead."
            for name in (".latexmkrc", "latexmkrc") if (project / name).is_file()]


def latexmk_command(
    engine: str, tex_name: str, outdir: Path | None = None, *, allow_shell_escape: bool = False,
) -> list[str]:
    """Build the latexmk command; shell escape is disabled by default so untrusted TeX cannot run external commands."""
    modes = {"xelatex": "-xelatex", "lualatex": "-lualatex", "pdflatex": "-pdf"}
    if engine not in modes:
        raise SystemExit(f"Unsupported engine: {engine}")
    command = [
        "latexmk",
        "-norc",  # rc files are Perl code that latexmk would run from the project directory
        modes[engine],
        "-interaction=nonstopmode",
        "-halt-on-error",
        "-file-line-error",
        "-recorder",  # writes <job>.fls so provenance lists only the files actually read
        "-shell-escape" if allow_shell_escape else "-no-shell-escape",
    ]
    if outdir is not None:
        command.append(f"-outdir={outdir}")
    command.append(tex_name)
    return command


def warning_summary(log_text: str) -> list[str]:
    found: list[str] = []
    for line in log_text.splitlines():
        compact = line.strip()
        if compact and any(pattern.search(compact) for pattern in SUMMARY_PATTERNS):
            if compact not in found:
                found.append(compact)
    return found


def enforce_strict(log_text: str, overfull_limit: float = DEFAULT_OVERFULL_LIMIT) -> None:
    failures = [
        line.strip()
        for line in log_text.splitlines()
        if any(pattern.search(line) for pattern in STRICT_PATTERNS)
    ]
    for line in log_text.splitlines():
        match = re.search(r"Overfull \\hbox \(([0-9.]+)pt too wide\)", line)
        if match and float(match.group(1)) > overfull_limit:
            failures.append(line.strip())
    if failures:
        unique = list(dict.fromkeys(failures))
        raise SystemExit("Strict LaTeX checks failed:\n" + "\n".join(unique[:40]))
