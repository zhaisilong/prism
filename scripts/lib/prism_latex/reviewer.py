#!/usr/bin/env python3.13
"""Convert reviewer-report drafts to a compact LaTeX report and optional PDF."""

from __future__ import annotations

import argparse
import datetime as dt
import re
import shutil
import sys
from pathlib import Path
from textwrap import dedent

from .build_support import (
    DEFAULT_OVERFULL_LIMIT,
    choose_engine,
    dependency_report,
    font_setup,
    project_version,
    warning_summary,
)
from .markdown import FENCE, IMAGE, PACKAGES, Renderer, fence_end
from .review_parser import (
    DEFAULT_TEXT,
    JOURNAL_SHORT_NAMES,
    Report,
    ReviewPoint,
    apply_overrides,
    clean_content_line,
    clean_markdown_heading,
    normalize_key,
    parse_report,
    read_text,
    trim_blank_lines,
)
from .review_outputs import destinations, publish_review, review_name
from .provenance import collect_build_info, write_build_info
from .build_script import write_build_script
from .runtime import Artifact, BuildJob, Workspace, build_info_path, execute_build, failure_log_path


SKILL_DIR = Path(__file__).resolve().parents[3] / "skills" / "reviewer-latex"
TEMPLATE_PATH = SKILL_DIR / "assets" / "reviewer_report_template.tex"

def has_cjk(text: str) -> bool:
    return any(
        "\u3000" <= char <= "\u303f"
        or "\u3400" <= char <= "\u4dbf"
        or "\u4e00" <= char <= "\u9fff"
        or "\uf900" <= char <= "\ufaff"
        or "\uff00" <= char <= "\uffef"
        or "\U00020000" <= char <= "\U0002ffff"
        for char in text
    )


def looks_like_title(text: str) -> bool:
    """Tell a short title from the first line of wrapped prose."""
    if text.endswith(tuple(".;,:!?。；，：！？")) or ". " in text:
        return False
    if has_cjk(text):
        return len(text) <= 20
    return not text[0].islower() and len(text) <= 60 and len(text.split()) <= 12


def local_heading(line: str, alone: bool) -> str | None:
    """Read a bold line, or a line between blank lines, as a heading when it looks like a title.

    Lines next to other text are left alone, because wrapped prose often starts
    with a capital letter or a number.
    """
    title = clean_markdown_heading(line)
    if not alone and not re.match(r"\s*(?:\*\*|__)", line) or len(title) > 120 or title.endswith((".", ";", ",")):
        return None
    if re.match(r"^(M|m)?\d+(\.\d+)*[.)]?\s+\S+", title):
        return title
    if re.match(r"^[A-Z][A-Za-z0-9 /,()_-]{8,}$", title) and len(title.split()) <= 12:
        return title
    return None


RENDERER = Renderer(("subsection*",) * 3, plain_heading=local_heading)


def render_lines(lines: list[str], default: str) -> str:
    return RENDERER.blocks("\n".join(lines)) or default


def split_numbered_item_text(text: str) -> tuple[str, list[str], bool]:
    text = text.strip()
    match = re.match(r"^(\*\*|__)(.+?)\1\s*(.*)$", text)
    if not match:
        return text, [], False

    heading = clean_point_heading(match.group(2))
    inline_body = match.group(3).strip()
    return heading, [inline_body] if inline_body else [], True


def clean_point_heading(text: str) -> str:
    return clean_markdown_heading(text).strip().rstrip(" .。")


def parse_review_points(lines: list[str]) -> tuple[list[str], list[ReviewPoint]]:
    """Split a section into the text before the first number and the numbered points."""
    intro: list[str] = []
    points: list[ReviewPoint] = []
    index = 0
    while index < len(lines):
        raw = lines[index]
        body = points[-1].body if points else intro
        end = fence_end(lines, index)[0] if FENCE.match(raw) else index + 1
        match = re.match(r"^(\d+)[.)]\s+(.+)$", clean_content_line(raw))
        if not match:
            body.extend(lines[index:end])
            index = end
            continue
        text, body, is_heading = split_numbered_item_text(match[2])
        is_heading = is_heading or raw.startswith(("#", "**", "__"))
        # A point often continues on the next line. Only a short title directly
        # above its explanation is a heading.
        following = lines[end].strip() if end < len(lines) else ""
        if (not is_heading and following and not re.match(r"\d+[.)]\s", lines[end])
                and looks_like_title(text) and not following[0].islower()):
            is_heading = True
        while not is_heading and end < len(lines) and not RENDERER.starts_block(lines, end, 0):
            text += " " + lines[end].strip()
            end += 1
        points.append(ReviewPoint(text, body, is_heading))
        index = end
    return trim_blank_lines(intro), points


def render_review_points(lines: list[str], default: str, start_number: int) -> tuple[str, int]:
    intro, points = parse_review_points(lines)
    if not points:
        return render_lines(lines, default), start_number

    output = [render_lines(intro, ""), ""] if intro else []
    number = start_number
    for point in points:
        body = trim_blank_lines(dedent("\n".join(point.body)).split("\n"))
        if point.is_heading or body and looks_like_title(point.text):
            heading = clean_point_heading(point.text)
            output.append(rf"\reviewpointheading{{{number}}}{{{RENDERER.inline(heading)}}}")
        else:
            output.append(rf"\reviewplainpoint{{{number}}}{{{RENDERER.inline(point.text)}}}")
        if body:
            output.append(r"\begin{reviewpointbody}")
            output.append(render_lines(body, ""))
            output.append(r"\end{reviewpointbody}")
        number += 1

    return "\n".join(output), number


def journal_short_name(journal: str) -> str:
    normalized = normalize_key(journal)
    if not normalized or normalized == "journal not specified":
        return "Journal"
    return JOURNAL_SHORT_NAMES.get(normalized, journal)


def render_font_setup(report: Report, engine: str, editor: bool) -> str:
    all_text = "\n".join(
        [report.journal, report.journal_short, report.review_round, report.title, report.decision if editor else ""]
        + [line for key, lines in report.sections.items() if editor or key != "notes" for line in lines]
    )
    return font_setup(engine, has_cjk(all_text))


def render_template(
    report: Report, date: str, report_title: str, body_sections: str, engine: str
) -> str:
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    editor = report_title.startswith("Confidential")
    decision_row = ""
    if editor and report.decision != "Not specified":
        decision_row = '\\metalabel{Decision} & \\textbf{\\color{accent}<<DECISION>>} \\\\'.replace("<<DECISION>>", RENDERER.inline(report.decision))
    journal_short = report.journal_short or journal_short_name(report.journal)

    replacements = {
        "<<FONT_SETUP>>": render_font_setup(report, engine, editor),
        "<<REPORT_TITLE>>": RENDERER.inline(report_title),
        "<<DOCUMENT_MARK>>": "Confidential" if report_title.startswith("Confidential") else "",
        "<<JOURNAL>>": RENDERER.inline(report.journal),
        "<<JOURNAL_SHORT>>": RENDERER.inline(journal_short),
        "<<ROUND>>": RENDERER.inline(report.review_round),
        "<<TITLE>>": RENDERER.inline(report.title),
        "<<DECISION_ROW>>": decision_row,
        "<<DATE>>": RENDERER.inline(date),
        "<<BODY_SECTIONS>>": body_sections,
    }
    for token, value in replacements.items():
        template = template.replace(token, value)
    return template


def render_report(report: Report, date: str, engine: str = "xelatex") -> str:
    major, next_number = render_review_points(report.sections["major"], DEFAULT_TEXT["major"], 1)
    minor, _ = render_review_points(report.sections["minor"], DEFAULT_TEXT["minor"], next_number)
    body_sections = "\n\n".join(
        [
            "\\reportsection{Overall Comments}\n" + render_lines(report.sections["overall"], DEFAULT_TEXT["overall"]),
            "\\reportsection{Major Concerns}\n" + major,
            "\\reportsection{Minor Concerns}\n" + minor,
        ]
    )
    return render_template(report, date, "Peer Review Report", body_sections, engine)


def render_editor_notes(report: Report, date: str, engine: str = "xelatex") -> str | None:
    notes = render_lines(report.sections["notes"], "")
    if not notes and report.decision == "Not specified":
        return None
    body_sections = "\\reportsection{Comments}\n" + notes if notes else ""
    return render_template(report, date, "Confidential Notes to Editor", body_sections, engine)


def compile_tex(
    tex_path: Path, engine: str, strict: bool = False, *,
    overfull_limit: float = DEFAULT_OVERFULL_LIMIT, failure_log: Path | None = None,
) -> tuple[Path, str]:
    result = execute_build(BuildJob(
        engine, tex_path.name, tex_path.parent, tex_path.parent,
        strict=strict, failure_context=str(tex_path),
        compile_log=tex_path.with_suffix(".compile.log"),
        overfull_limit=overfull_limit, failure_log=failure_log,
    ))
    return result.pdf, result.log


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=f"Prism {project_version()}")
    parser.add_argument("input", nargs="?", type=Path, help="Input .md, .txt, .docx, or text-based .pdf file")
    parser.add_argument("--outdir", type=Path, help="Final output directory; defaults beside the input. Compilation uses a temporary directory.")
    parser.add_argument("--out", type=Path, help="Author-facing output path; takes precedence over --outdir. With --no-compile, the suffix becomes .tex.")
    parser.add_argument("--basename", help="Output base name without extension.")
    parser.add_argument("--journal", help="Journal name override.")
    parser.add_argument("--journal-short", help="Short journal name for the page header.")
    parser.add_argument("--round", dest="review_round", help="Positive review round.")
    parser.add_argument("--short-title", help="Stable English short title for filenames.")
    parser.add_argument("--title", help="Paper title override.")
    parser.add_argument("--decision", help="Decision/recommendation override.")
    parser.add_argument("--date", default=dt.date.today().isoformat(), help="Printed date, default: today.")
    parser.add_argument("--engine", choices=("auto", "xelatex", "lualatex"), default="auto", help="LaTeX engine.")
    parser.add_argument("--strict", action="store_true", help="Fail on missing glyphs, unresolved references, or overfull boxes")
    parser.add_argument("--overfull-limit", type=float, default=DEFAULT_OVERFULL_LIMIT, metavar="PT", help="Largest overfull hbox, in pt, tolerated by --strict (default: %(default)s)")
    parser.add_argument("--keep-work", action="store_true", help="Keep the temporary build directory")
    parser.add_argument("--check-deps", action="store_true", help="Check commands, packages, and optional input support")
    parser.add_argument("--no-compile", action="store_true", help="Export persistent author/editor .tex files without requiring a TeX compiler.")
    parser.add_argument("--no-build-script", action="store_true", help="Do not create prism-build.sh after a successful build")
    parser.add_argument("--force-build-script", action="store_true", help="Back up and replace a conflicting prism-build.sh")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    if args.check_deps:
        ok, rows = dependency_report(args.engine, ("fancyhdr.sty", *PACKAGES))
        rows.append(f"DOCX input: {'python-docx available' if _module_available('docx') else 'python-docx missing'}")
        rows.append(f"PDF input: {'available' if _module_available('pypdf') or shutil.which('pdftotext') else 'optional pypdf/pdftotext missing'}")
        print("\n".join(rows))
        return 0 if ok else 1
    if args.input is None:
        raise SystemExit("INPUT is required unless --check-deps is used.")

    input_path = args.input.expanduser().resolve()
    if not input_path.exists():
        raise SystemExit(f"Input file not found: {input_path}")
    if not input_path.is_file():
        raise SystemExit(f"Input is not a file: {input_path}")

    report = parse_report(read_text(input_path))
    apply_overrides(report, args)
    identity = review_name(input_path, report)
    basename = args.basename or identity
    if not re.fullmatch(r"[a-z0-9]+(?:[_-][a-z0-9]+)*", basename):
        raise SystemExit("Use lowercase English fields for --basename.")
    destination, editor_destination = destinations(input_path, basename, args)
    images = sum(len(IMAGE.findall(line)) for lines in report.sections.values() for line in lines)
    if images:
        print(f"Warning: reviews do not embed images; {images} shown as [Image: ...].", file=sys.stderr)

    engine = (
        "xelatex" if args.engine == "auto" else args.engine
    ) if args.no_compile else choose_engine(args.engine)
    workspace = Workspace("prism-review-latex.", keep=args.keep_work)
    outdir = workspace.path
    try:
        tex_path = outdir / f"{basename}.tex"
        tex_path.write_text(render_report(report, args.date, engine), encoding="utf-8")
        editor_notes_tex = render_editor_notes(report, args.date, engine)
        editor_notes_path = None
        if editor_notes_tex:
            editor_notes_path = outdir / f"{basename}_editor_notes.tex"
            editor_notes_path.write_text(editor_notes_tex, encoding="utf-8")
        if args.no_compile:
            artifacts = [Artifact(tex_path, destination)]
            if editor_notes_path:
                artifacts.append(Artifact(editor_notes_path, editor_destination))
            publish_review(input_path, identity, artifacts, editor_destination)
            for artifact in artifacts:
                print(f"Wrote TeX: {artifact.destination}")
            return 0
        pdf_path, log = compile_tex(
            tex_path, engine, args.strict,
            overfull_limit=args.overfull_limit, failure_log=failure_log_path(destination),
        )
        warnings = warning_summary(log)
        if warnings:
            print("LaTeX warnings:\n" + "\n".join(warnings[:20]), file=sys.stderr)
        editor_notes_pdf = None
        if editor_notes_path:
            editor_notes_pdf, editor_log = compile_tex(
                editor_notes_path, engine, args.strict,
                overfull_limit=args.overfull_limit, failure_log=failure_log_path(editor_destination),
            )
            editor_warnings = warning_summary(editor_log)
            if editor_warnings:
                print("Editor-notes LaTeX warnings:\n" + "\n".join(editor_warnings[:20]), file=sys.stderr)
        artifacts = [Artifact(pdf_path, destination)]
        if editor_notes_pdf:
            artifacts.append(Artifact(editor_notes_pdf, editor_destination))
        info = collect_build_info(
            workflow="reviewer-latex", engine=engine, pdf=pdf_path, inputs=(input_path,),
            root=input_path.parent, strict=args.strict, warnings=warnings,
        )
        artifacts.append(Artifact(write_build_info(outdir / "build-info.json", info), build_info_path(destination)))
        publish_review(input_path, identity, artifacts, editor_destination)
        for artifact in artifacts:
            if artifact.destination.suffix == ".pdf":
                print(f"Wrote PDF: {artifact.destination}")
        if not args.no_build_script and args.decision is None:
            script_options = ["--engine", args.engine, "--date", args.date, "--basename", basename]
            for option, value in (
                ("--journal", args.journal),
                ("--journal-short", args.journal_short),
                ("--short-title", args.short_title),
                ("--round", args.review_round),
                ("--title", args.title),
            ):
                if value is not None:
                    script_options.extend([option, value])
            if args.strict:
                script_options.append("--strict")
            if args.overfull_limit != DEFAULT_OVERFULL_LIMIT:
                script_options.extend(["--overfull-limit", str(args.overfull_limit)])
            write_build_script(
                workflow="reviewer-latex",
                input_path=input_path,
                output_path=destination,
                project_dir=input_path.parent,
                options=script_options,
                force=args.force_build_script,
            )
        return 0
    finally:
        workspace.__exit__(None, None, None)
        if args.keep_work:
            print(f"Kept work directory: {outdir}", file=sys.stderr)


def _module_available(name: str) -> bool:
    try:
        __import__(name)
    except ImportError:
        return False
    return True


if __name__ == "__main__":
    sys.exit(main())
