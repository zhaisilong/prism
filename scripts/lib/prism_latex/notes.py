#!/usr/bin/env python3.13
"""Render and compile a single note with the bundled Prism template (English base, Chinese layered on)."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from collections.abc import Callable
from pathlib import Path

from .build_support import (
    DEFAULT_OVERFULL_LIMIT,
    choose_engine,
    dependency_report,
    font_setup as portable_font_setup,
    project_version,
)
from .markdown import PACKAGES, Renderer, escape_text, image_file, read_text
from .note_parser import extract_note_dates, file_created_date, file_updated_date, split_title
from .provenance import recorded_inputs, collect_build_info, write_build_info
from .build_script import write_build_script
from .runtime import Artifact, BuildJob, Workspace, build_info_path, execute_build, failure_log_path, publish_artifacts


SKILL_DIR = Path(__file__).resolve().parents[3] / "skills" / "notes-latex"
TEMPLATE_PATH = SKILL_DIR / "assets" / "note_template.tex"
HEADINGS = ("tightsection", "tightsubsection", "tightsubsubsection")


def render_wrapped_document(
    source: Path,
    text: str,
    title_override: str | None,
    created_date: str | None,
    updated_date: str | None,
    engine: str = "xelatex",
    image: Callable[[str], str | None] | None = None,
) -> str:
    extracted_created, extracted_updated, content_text = extract_note_dates(text)
    created = created_date or extracted_created or file_created_date(source)
    updated = updated_date or extracted_updated or file_updated_date(source)
    title, body_text = split_title(source, content_text, title_override)
    renderer = Renderer(HEADINGS, citations=True, image=image)
    body = renderer.blocks(body_text)
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    chinese = bool(re.search(r"[\u3400-\u9fff\uf900-\ufaff\U00020000-\U0002ffff]", title + content_text))
    replacements = {
        "<<FONT_SETUP>>": portable_font_setup(engine, chinese),
        "<<PDF_TITLE>>": escape_text(title),
        "<<TITLE>>": renderer.inline(title),
        "<<META>>": renderer.inline(f"创建日期：{created}；更新日期：{updated}" if chinese else f"Created: {created} | Updated: {updated}"),
        "<<BODY>>": body or r"\textit{No content.}",
    }
    for token, value in replacements.items():
        template = template.replace(token, value)
    return template


def render_source(
    source: Path,
    title: str | None,
    created_date: str | None,
    updated_date: str | None,
    engine: str = "xelatex",
    image: Callable[[str], str | None] | None = None,
) -> str:
    text = read_text(source)
    if source.suffix.lower() == ".tex" and re.search(r"\\documentclass(?:\[[^\]]+\])?\{", text):
        return text
    if source.suffix.lower() not in {".md", ".txt", ".tex"}:
        raise SystemExit(f"Unsupported note type: {source.suffix}. Use .md, .txt, or .tex.")
    return render_wrapped_document(source, text, title, created_date, updated_date, engine, image)


class NoteImages:
    """Copy local images into the build directory under names that are safe in TeX."""

    def __init__(self, source_dir: Path, workdir: Path) -> None:
        self.source_dir, self.workdir = source_dir, workdir
        self.names: dict[Path, str] = {}
        self.skipped: list[str] = []

    def __call__(self, target: str) -> str | None:
        path = image_file(target, self.source_dir)
        if path is None:
            self.skipped.append(f"Image not embedded: {target} (use an existing local PDF, PNG, or JPEG file)")
            return None
        if path not in self.names:
            self.names[path] = f"note-image-{len(self.names) + 1:03d}{path.suffix.lower()}"
            shutil.copyfile(path, self.workdir / self.names[path])
        return self.names[path]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=f"Prism {project_version()}")
    parser.add_argument("source", nargs="?", type=Path, help="Source .md, .txt, or .tex note")
    parser.add_argument("--workdir", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--out", type=Path, help="Output PDF path; defaults beside the source")
    parser.add_argument("--title", help="Override the rendered note title")
    parser.add_argument("--created-date", help="Override the rendered creation date")
    parser.add_argument("--updated-date", help="Override the rendered update date")
    parser.add_argument("--date", help="Backward-compatible alias for --updated-date")
    parser.add_argument("--engine", choices=("auto", "xelatex", "lualatex"), default="auto")
    parser.add_argument("--strict", action="store_true", help="Fail on missing glyphs, unresolved references, or overfull boxes")
    parser.add_argument("--overfull-limit", type=float, default=DEFAULT_OVERFULL_LIMIT, metavar="PT", help="Largest overfull hbox, in pt, tolerated by --strict (default: %(default)s)")
    parser.add_argument("--keep-work", action="store_true", help="Keep the temporary build directory")
    parser.add_argument("--check-deps", action="store_true", help="Check required commands and TeX packages, then exit")
    parser.add_argument("--no-build-script", action="store_true", help="Do not create prism-build.sh after a successful build")
    parser.add_argument("--force-build-script", action="store_true", help="Back up and replace a conflicting prism-build.sh")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.check_deps:
        ok, rows = dependency_report(args.engine, ("graphicx.sty", *PACKAGES))
        print("\n".join(rows))
        return 0 if ok else 1
    if args.source is None:
        raise SystemExit("SOURCE is required unless --check-deps is used.")

    source = args.source.expanduser().resolve()
    if not source.exists():
        raise SystemExit(f"Source not found: {source}")
    if not source.is_file():
        raise SystemExit(f"Source is not a file: {source}")

    engine = choose_engine(args.engine)
    destination = args.out.expanduser().resolve() if args.out else source.with_suffix(".pdf")
    if destination == source:
        raise SystemExit("The output path must not replace the source file.")
    workspace = Workspace("prism-notes-latex.", args.workdir, keep=args.keep_work)
    workdir = workspace.path
    try:
        updated_date = args.updated_date or args.date
        images = NoteImages(source.parent, workdir)
        tex = render_source(source, args.title, args.created_date, updated_date, engine, images)
        if images.skipped and args.strict:
            raise SystemExit("Strict note checks failed:\n" + "\n".join(images.skipped))
        output = workdir / "main.tex"
        output.write_text(tex, encoding="utf-8")
        env = os.environ.copy()
        search = str(source.parent) + "//" + os.pathsep
        for variable in ("TEXINPUTS", "BIBINPUTS", "BSTINPUTS"):
            env[variable] = search + env.get(variable, "")
        result = execute_build(BuildJob(
            engine, output.name, workdir, workdir,
            env=env, strict=args.strict, compile_log=workdir / "compile.log",
            failure_context=str(source), overfull_limit=args.overfull_limit,
            failure_log=failure_log_path(destination),
        ))
        pdf = result.pdf
        warnings = [*images.skipped, *result.warnings]
        if warnings:
            print("Build warnings:", file=sys.stderr)
            print("\n".join(warnings[:20]), file=sys.stderr)
        info = collect_build_info(
            workflow="notes-latex", engine=engine, pdf=pdf, inputs=(source, *images.names, *recorded_inputs(output.with_suffix(".fls"), source.parent)),
            root=source.parent, strict=args.strict, warnings=warnings,
        )
        info_source = write_build_info(workdir / "build-info.json", info)
        publish_artifacts((
            Artifact(pdf, destination),
            Artifact(info_source, build_info_path(destination)),
        ))
        print(f"Wrote PDF: {destination}")
        if not args.no_build_script:
            script_options = ["--engine", args.engine]
            if args.title is not None:
                script_options.extend(["--title", args.title])
            if args.created_date is not None:
                script_options.extend(["--created-date", args.created_date])
            if updated_date is not None:
                script_options.extend(["--updated-date", updated_date])
            if args.strict:
                script_options.append("--strict")
            if args.overfull_limit != DEFAULT_OVERFULL_LIMIT:
                script_options.extend(["--overfull-limit", str(args.overfull_limit)])
            write_build_script(
                workflow="notes-latex",
                input_path=source,
                output_path=destination,
                project_dir=source.parent,
                options=script_options,
                force=args.force_build_script,
            )
        return 0
    finally:
        workspace.__exit__(None, None, None)
        if args.keep_work:
            print(f"Kept work directory: {workdir}", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
