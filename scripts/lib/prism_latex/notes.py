#!/usr/bin/env python3
"""用内置 Prism 模板渲染并编译单篇笔记（英文字体为底，叠加中文支持）。"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .build_support import (
    DEFAULT_OVERFULL_LIMIT,
    choose_engine,
    dependency_report,
    font_setup as portable_font_setup,
    project_version,
)
from .provenance import collect_build_info, write_build_info
from .build_script import write_build_script
from .runtime import Artifact, BuildJob, Workspace, build_info_path, execute_build, failure_log_path, publish_artifacts


SKILL_DIR = Path(__file__).resolve().parents[3] / "skills" / "notes-latex"
TEMPLATE_PATH = SKILL_DIR / "assets" / "note_template.tex"

# Re-export note helpers for existing integrations.
from .note_parser import *  # noqa: F401,F403


def render_wrapped_document(
    source: Path,
    text: str,
    title_override: str | None,
    created_date: str | None,
    updated_date: str | None,
    engine: str = "xelatex",
) -> str:
    extracted_created, extracted_updated, content_text = extract_note_dates(text)
    created = created_date or extracted_created or file_created_date(source)
    updated = updated_date or extracted_updated or file_updated_date(source)
    title, skip_first_h1 = infer_title(source, content_text, title_override)
    body = render_note_blocks(content_text, skip_first_h1=skip_first_h1)
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    replacements = {
        # The generated date labels are Chinese even when the source, title,
        # and filename are English. Always prepare CJK for wrapped notes.
        "<<FONT_SETUP>>": portable_font_setup(engine, True),
        "<<PDF_TITLE>>": escape_text_segment(title),
        "<<TITLE>>": render_inline(title),
        "<<META>>": render_inline(f"创建日期：{created}；更新日期：{updated}"),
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
) -> str:
    text = read_text(source)
    if source.suffix.lower() == ".tex" and re.search(r"\\documentclass(?:\[[^\]]+\])?\{", text):
        return text
    if source.suffix.lower() not in {".md", ".txt", ".tex"}:
        raise SystemExit(f"不支持的笔记类型：{source.suffix}。请使用 .md、.txt 或 .tex。")
    return render_wrapped_document(source, text, title, created_date, updated_date, engine)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=f"Prism {project_version()}")
    parser.add_argument("source", nargs="?", type=Path, help="笔记源文件（.md、.txt 或 .tex）")
    parser.add_argument("--workdir", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--out", type=Path, help="输出 PDF 路径；默认与源文件同目录")
    parser.add_argument("--title", help="覆盖笔记标题")
    parser.add_argument("--created-date", help="覆盖创建日期")
    parser.add_argument("--updated-date", help="覆盖更新日期")
    parser.add_argument("--date", help="--updated-date 的别名")
    parser.add_argument("--engine", choices=("auto", "xelatex", "lualatex"), default="auto")
    parser.add_argument("--strict", action="store_true", help="缺字、引用未定义或 Overfull 超限时失败")
    parser.add_argument("--overfull-limit", type=float, default=DEFAULT_OVERFULL_LIMIT, metavar="PT", help="严格模式下允许的最大 Overfull hbox（pt，默认 2.0）")
    parser.add_argument("--keep-work", action="store_true", help="保留临时构建目录")
    parser.add_argument("--check-deps", action="store_true", help="检查所需命令与 TeX 宏包后退出")
    parser.add_argument("--no-build-script", action="store_true", help="构建成功后不生成 prism-build.sh")
    parser.add_argument("--force-build-script", action="store_true", help="备份并替换冲突的 prism-build.sh")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.check_deps:
        ok, rows = dependency_report(
            args.engine,
            ("tabularx.sty", "booktabs.sty", "longtable.sty", "amsmath.sty", "amssymb.sty"),
        )
        print("\n".join(rows))
        return 0 if ok else 1
    if args.source is None:
        raise SystemExit("除 --check-deps 外，必须提供 SOURCE。")

    source = args.source.expanduser().resolve()
    if not source.exists():
        raise SystemExit(f"未找到源文件：{source}")
    if not source.is_file():
        raise SystemExit(f"源路径不是文件：{source}")

    engine = choose_engine(args.engine)
    destination = args.out.expanduser().resolve() if args.out else source.with_suffix(".pdf")
    if destination == source:
        raise SystemExit("输出路径不得覆盖源文件。")
    workspace = Workspace("prism-notes-latex.", args.workdir, keep=args.keep_work)
    workdir = workspace.path
    try:
        updated_date = args.updated_date or args.date
        tex = render_source(source, args.title, args.created_date, updated_date, engine)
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
        warnings = result.warnings
        if warnings:
            print("LaTeX 警告：", file=sys.stderr)
            print("\n".join(warnings[:20]), file=sys.stderr)
        info = collect_build_info(
            workflow="notes-latex", engine=engine, inputs=(source,),
            root=source.parent, strict=args.strict, warnings=warnings,
        )
        info_source = write_build_info(workdir / "build-info.json", info)
        publish_artifacts((
            Artifact(pdf, destination),
            Artifact(info_source, build_info_path(destination)),
        ))
        print(f"已生成 PDF：{destination}")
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
            print(f"已保留工作目录：{workdir}", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
