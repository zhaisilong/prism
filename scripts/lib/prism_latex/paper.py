#!/usr/bin/env python3
"""初始化或编译可移植的学术 LaTeX 论文（英文模板为底，叠加中文支持）。"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

from .build_support import (
    choose_engine,
    dependency_report,
    project_version,
)
from .build_script import write_build_script
from .build_support import DEFAULT_OVERFULL_LIMIT
from .provenance import collect_build_info, write_build_info
from .runtime import Artifact, BuildJob, Workspace, build_info_path, execute_build, failure_log_path, publish_artifacts
from .project import load_project_config
from .templates import (
    initialize,
    resolve_template,
    template_choices,
    template_engine,
    template_isolated_build,
    template_packages,
    template_profile,
    template_resources,
    template_article_type,
    article_type_choices,
    format_template_catalog,
)

SOURCE_SUFFIXES = (".tex", ".bib", ".sty", ".cls", ".bst")  # 记入构建溯源的源文件类型


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--version", action="version", version=f"Prism {project_version()}")
    result.add_argument("paper_dir", nargs="?", type=Path, help="论文目录")
    result.add_argument("--init", metavar="TARGET_DIR", type=Path, help="创建新的论文项目")
    result.add_argument("--list-templates", action="store_true", help="列出可用的论文模板")
    result.add_argument("--group-by", choices=("none", "publisher"), help="--list-templates 的分组方式（默认不分组）")
    result.add_argument("--template", choices=template_choices(), help="--init 或 --check-deps 使用的模板别名或稳定 ID（默认 prism）")
    result.add_argument("--article-type", choices=article_type_choices(), help="多稿型模板的内容类型，配合 --init 或 --check-deps 使用；默认值见模板目录")
    result.add_argument("--template-source", metavar="PATH", type=Path, help="显式指定本地官方模板包或目录；默认离线初始化")
    result.add_argument("--language", choices=("bilingual", "english"), help="初始化或依赖预览的语言配置（新项目默认 bilingual：英文为底，叠加中文）")
    result.add_argument("--main", default="main.tex", help="相对 PAPER_DIR 的主 TeX 路径")
    result.add_argument("--out", type=Path, help="输出 PDF 路径")
    result.add_argument("--engine", choices=("auto", "xelatex", "lualatex", "pdflatex"), default="auto")
    result.add_argument("--strict", action="store_true", help="缺字、引用未定义或 Overfull 超限时失败")
    result.add_argument("--overfull-limit", type=float, default=DEFAULT_OVERFULL_LIMIT, metavar="PT", help="严格模式下允许的最大 Overfull hbox（pt，默认 2.0）")
    result.add_argument("--keep-work", action="store_true", help="保留临时构建目录")
    result.add_argument("--check-deps", action="store_true", help="检查所需命令与 TeX 宏包")
    result.add_argument("--force", action="store_true", help="备份并替换已存在的 --init 目标")
    result.add_argument("--no-build-script", action="store_true", help="构建成功后不生成 prism-build.sh")
    result.add_argument("--force-build-script", action="store_true", help="备份并替换冲突的 prism-build.sh")
    return result


def resolve_main(paper_dir: Path, relative: str) -> Path:
    root = paper_dir.expanduser().resolve()
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise SystemExit("--main 必须位于 PAPER_DIR 内。") from exc
    if not candidate.is_file():
        raise SystemExit(f"未找到主 TeX 文件：{candidate}")
    return candidate


def main(argv: list[str] | None = None) -> int:
    argument_parser = parser()
    args = argument_parser.parse_args(argv)
    if args.group_by is not None and not args.list_templates:
        argument_parser.error("--group-by 需要与 --list-templates 一起使用。")
    if args.list_templates:
        if args.paper_dir or args.init or args.check_deps or args.template or args.template_source or args.force or args.language or args.article_type:
            argument_parser.error("--list-templates 不能与项目、初始化或依赖检查选项同时使用。")
        print(format_template_catalog(args.group_by or "none"))
        return 0
    if args.init and (args.paper_dir or args.check_deps):
        argument_parser.error("--init TARGET_DIR 不能与 PAPER_DIR 或 --check-deps 同时使用。")
    if args.template and not (args.init or args.check_deps):
        argument_parser.error("--template 仅支持与 --init 或 --check-deps 一起使用。")
    if args.language and not (args.init or args.check_deps):
        argument_parser.error("--language 仅支持与 --init 或 --check-deps 一起使用。")
    if args.article_type and not (args.init or args.check_deps):
        argument_parser.error("--article-type 仅支持与 --init 或 --check-deps 一起使用。")
    selected_template = resolve_template(args.template) if args.template else None
    if args.template_source and not (args.init and selected_template and template_profile(selected_template)["source"]):
        argument_parser.error("--template-source 需要配合 --init，且所选模板须接受官方模板包。")
    if args.force and not args.init:
        argument_parser.error("--force 需要配合 --init TARGET_DIR。")
    if args.init:
        init_template = selected_template or "prism"
        language = args.language or "bilingual"
        requested = template_engine(init_template, args.engine, language)
        default = template_engine(init_template, "auto", language)
        if args.engine != "auto" and default != "auto" and requested != default:
            argument_parser.error("--init 由 --language 决定引擎；构建已有项目时再使用 --engine。")
        return initialize(args.init, args.force, init_template, args.template_source, language, args.article_type)

    paper_dir = args.paper_dir.expanduser().resolve() if args.paper_dir else None
    if paper_dir is not None and not paper_dir.is_dir():
        raise SystemExit(f"未找到论文目录：{paper_dir}")
    project = load_project_config(paper_dir) if paper_dir and not selected_template else None
    template = selected_template or (project.template if project else None)
    if args.check_deps and paper_dir is None and template is None:
        template = "prism"
    try:
        if args.article_type:
            template_article_type(template or "prism", args.article_type)
    except ValueError as exc:
        argument_parser.error(str(exc))
    variant = project.variant if project else None
    if args.language:
        language = args.language
    elif project:
        language = project.language
    else:
        language = "bilingual" if args.check_deps else None
    requested_engine = template_engine(template, args.engine, language)
    if args.check_deps:
        is_prism = not template or resolve_template(template) == "prism"
        ok, rows = dependency_report(
            requested_engine, template_packages(template, requested_engine, variant, language),
            include_latin_fonts=is_prism, include_cjk=is_prism or language == "bilingual",
        )
        bibtex = shutil.which("bibtex")
        rows.append(f"bibtex: {bibtex or 'MISSING'}")
        ok = ok and bool(bibtex)
        if paper_dir:
            for filename in template_resources(template, variant, language):
                exists = (paper_dir / filename).is_file()
                rows.append(f"{filename}: {paper_dir / filename if exists else 'MISSING'}")
                ok = ok and exists
        print("\n".join(rows))
        return 0 if ok else 1
    if paper_dir is None:
        raise SystemExit("除 --init、--list-templates、--version 或 --check-deps 外，必须提供 PAPER_DIR。")

    main_path = resolve_main(paper_dir, args.main)
    destination = (args.out.expanduser() if args.out else paper_dir / f"{main_path.stem}.pdf").resolve()
    if destination.suffix.lower() != ".pdf":
        raise SystemExit("解析后的输出路径必须以 .pdf 结尾，且不得覆盖源文件。")
    if destination == main_path:
        raise SystemExit("输出路径不得覆盖主 TeX 文件。")
    engine = choose_engine(requested_engine)
    relative_main = str(main_path.relative_to(paper_dir))

    env = os.environ.copy()
    search = str(paper_dir) + "//" + os.pathsep
    env["TEXINPUTS"] = search + env.get("TEXINPUTS", "")
    env["BIBINPUTS"] = search + env.get("BIBINPUTS", "")
    env["BSTINPUTS"] = search + env.get("BSTINPUTS", "")
    # achemso and rsc write per-job BibTeX control files. BibTeX searches
    # its working directory before BIBINPUTS, so use an isolated directory
    # to avoid writing or selecting unrelated files from the source project.
    isolate_cwd = template_isolated_build(template)
    workspace = Workspace(prefix="prism-paper-latex.", keep=args.keep_work)
    try:
        with workspace:
            workdir = workspace.path
            result = execute_build(BuildJob(
                engine=engine, tex_input=str(main_path) if isolate_cwd else relative_main,
                cwd=workdir if isolate_cwd else paper_dir, output_dir=workdir, env=env,
                strict=args.strict, compile_log=workdir / "compile.log",
                failure_context=str(main_path), tail_lines=100, outdir_argument=True,
                failure_log=failure_log_path(destination), overfull_limit=args.overfull_limit,
            ))
            if result.warnings:
                print("LaTeX 警告：\n" + "\n".join(result.warnings[:30]), file=sys.stderr)
            info = collect_build_info(
                workflow="paper-latex", engine=engine, inputs=(path for suffix in SOURCE_SUFFIXES for path in paper_dir.rglob(f"*{suffix}")),
                root=paper_dir, strict=args.strict, warnings=result.warnings,
            )
            info_source = write_build_info(workdir / "build-info.json", info)
            publish_artifacts((
                Artifact(result.pdf, destination),
                Artifact(info_source, build_info_path(destination)),
            ))
            print(f"已生成 PDF：{destination}")
            if not args.no_build_script:
                script_options = ["--main", args.main, "--engine", args.engine]
                if args.strict:
                    script_options.append("--strict")
                if args.overfull_limit != DEFAULT_OVERFULL_LIMIT:
                    script_options.extend(["--overfull-limit", str(args.overfull_limit)])
                legacy_xe_override = (
                    language is None and args.engine == "xelatex"
                    and os.path.lexists(paper_dir / "prism-build.sh")
                    and not args.force_build_script
                )
                if legacy_xe_override:
                    print("警告：已保留现有 prism-build.sh；使用 --force-build-script 可更新为 XeLaTeX。", file=sys.stderr)
                else:
                    write_build_script(
                        workflow="paper-latex",
                        input_path=main_path,
                        output_path=destination,
                        project_dir=paper_dir,
                        options=script_options,
                        force=args.force_build_script,
                    )
            return 0
    finally:
        if args.keep_work:
            print(f"已保留工作目录：{workspace.path}", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
