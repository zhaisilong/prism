"""Unified command line for Prism."""
import argparse
from pathlib import Path
import re
import sys

from . import catalog_cli, notes, paper, review_parser, reviewer
from .build_support import project_version
from .catalog import CATALOG
from .names import FIELD, REVIEW, select_template
from .project import load_project_config


def init(argv):
    parser = argparse.ArgumentParser(prog="prism init", description="Create a new paper with a pinned template.")
    parser.add_argument("target", type=Path)
    parser.add_argument("--template", default="prism-manuscript", help="Journal and type, optionally followed by -vYYYYMMDD")
    parser.add_argument("--language", choices=("english", "bilingual"), default="bilingual")
    parser.add_argument("--template-source", type=Path)
    parser.add_argument("--force", action="store_true", help="Back up an existing target before replacement")
    args = parser.parse_args(argv)
    if not re.fullmatch(FIELD, args.target.name):
        parser.error("Use lowercase English project names with underscores, e.g. peptide_affinity.")
    try:
        alias, kind = select_template(args.template)
    except ValueError as exc:
        parser.error(str(exc))
    flags = ["--init", str(args.target), "--template", alias, "--language", args.language]
    if CATALOG.templates[alias].article_types:
        flags.extend(["--article-type", kind])
    if args.force:
        flags.append("--force")
    if args.template_source:
        flags.extend(["--template-source", str(args.template_source)])
    return paper.main(flags)


REVIEW_FIELDS = {"review_round", "journal_short", "review_id"}
HEADING = re.compile(r"^\s{0,3}(?:#{1,6}\s+\S|(?:\*\*|__)[^*_].*(?:\*\*|__)\s*$)")


def looks_like_review(text):
    """Detect a review only from strong signals so that ordinary notes stay notes."""
    sections, header, title = set(), True, True
    lines = [line for line in text.splitlines() if line.strip()]
    for line, following in zip(lines, [*lines[1:], ""]):
        # Check the audience before skipping a title or ignoring ambiguous headings.
        if review_parser.has_private_review_label(line, following):
            return True
        if header:
            # Review metadata counts only in the leading block, after an optional title.
            if title and line.lstrip().startswith("# "):
                title = False
                continue
            title = False
            try:
                field = review_parser.parse_metadata_line(line)
            except SystemExit:
                field = None
            if field and field[0] in REVIEW_FIELDS:
                return True
            header = bool(field)
        if not HEADING.match(line):
            continue
        try:
            section = review_parser.classify_heading(line)
        except SystemExit:
            continue
        if section:
            sections.add(section)
    # A single "Notes" or "Summary" heading is common in research notes. Require
    # a major or minor section plus at least one other review section.
    return bool(sections & {"major", "minor"}) and len(sections) >= 2


def workflow(path, explicit=None):
    if path.is_dir():
        if explicit:
            raise SystemExit("Pass a single file with --as note or --as review.")
        return "paper"
    if explicit:
        return explicit
    if REVIEW.fullmatch(path.stem) or path.suffix.lower() in (".docx", ".pdf"):
        return "review"
    if path.suffix.lower() in (".md", ".txt") and looks_like_review(review_parser.read_text(path)):
        return "review"
    return "note"


def explain_review_error(error, path, explicit=None):
    """Point to --as note when Prism itself chose the review workflow from the text."""
    if explicit or REVIEW.fullmatch(path.stem) or path.suffix.lower() not in (".md", ".txt"):
        return str(error)
    return f"{error}\nPrism read {path.name} as a peer review. If it is an ordinary note, add --as note."


def build_parser():
    # Collect the existing workflow options once for routing and help. The
    # selected adapter validates its own option combinations and types.
    parser = argparse.ArgumentParser(prog="prism build", allow_abbrev=False)
    parser.add_argument("path", nargs="?", type=Path, help="Paper directory (default: .), note or review file")
    parser.add_argument("--as", dest="kind", choices=("note", "review"), help="Choose a file workflow explicitly")
    parser.add_argument("--all", action="store_true", help="Build main and standalone supplementary documents")
    excluded = {"init", "template", "template_source", "language", "force", "group_by",
                "list_templates", "article_type", "help", "version", "workdir"}
    seen = set()
    for factory in (paper.parser, notes.build_parser, reviewer.build_arg_parser):
        for action in factory()._actions:
            if not action.option_strings or action.dest in seen or action.dest in excluded:
                continue
            seen.add(action.dest)
            kwargs = {"action": "store_true"} if action.nargs == 0 else {}
            parser.add_argument(*action.option_strings, dest=action.dest, help=action.help, **kwargs)
    return parser


def build(argv):
    parser = build_parser()
    args = parser.parse_args(argv)
    routing = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    routing.add_argument("--as")
    routing.add_argument("--all", action="store_true")
    _, options = routing.parse_known_args(argv)
    path = (args.path or Path.cwd()).expanduser()
    if args.path is None:
        options.insert(0, str(path))
    if not path.exists():
        parser.error(f"Path does not exist: {path}")
    kind = workflow(path, args.kind)
    if not args.all:
        adapter = {"paper": paper, "review": reviewer, "note": notes}[kind]
        try:
            return adapter.main(options)
        except review_parser.ReviewInputError as exc:
            raise SystemExit(explain_review_error(exc, path, args.kind)) from exc
    if kind != "paper" or args.out or args.main or args.check_deps:
        parser.error("--all requires a paper directory without --out, --main or --check-deps")
    project = load_project_config(path)
    for filename in (project.main, project.supplementary):
        if filename:
            paper.resolve_main(path, filename)
    result = paper.main(options)
    if not result and project.supplementary:
        return paper.main([*options, "--main", project.supplementary, "--no-build-script"])
    return result


def main(argv):
    parser = argparse.ArgumentParser(prog="prism", description="Local LaTeX projects, notes and reviews.")
    parser.add_argument("--version", action="version", version=f"Prism {project_version()}")
    parser.add_argument("command", choices=["init", "build", "templates", "doctor"])
    command = parser.parse_args(argv[:1]).command
    args = argv[1:]
    try:
        match command:
            case "init":
                return init(args)
            case "build":
                return build(args)
            case "templates":
                return catalog_cli.main(args, public=True)
            case "doctor":
                from .doctor import main as doctor
                return doctor(args)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
