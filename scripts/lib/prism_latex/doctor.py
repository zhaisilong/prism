"""Read-only local checks for file conventions and common source errors."""
import argparse
from collections import Counter
from pathlib import Path
import re
import sys
from urllib.parse import unquote

from . import markdown, notes, paper, reviewer
from .build_support import ignored_rc_files
from .cli import explain_review_error, workflow
from .names import ASSET, FIELD, template_drift, valid_note
from .project import load_project_config, local_path
from .review_parser import ReviewInputError
from .review_outputs import check_outputs, destinations, review_name

COMMAND = re.compile(
    r"\\(input|include|includegraphics|bibliography|addbibresource|label|(?:auto|eq|page|[cC])?ref|"
    r"bibitem|(?:no|auto|text|para|super)?[cC]ite(?:[tp]|alt|alp|author|year(?:par)?|num)?)\*?\s*(?:\[[^\]]*\]\s*)*\{([^{}]*)\}"
)


def tex_code(text):
    text = re.sub(r"\\begin\{(verbatim\*?|lstlisting|comment|minted)\}.*?\\end\{\1\}", "", text, flags=re.S)
    text = re.sub(r"\\verb\*?([^\w\s]).*?\1", "", text)
    return re.sub(r"(?<!\\)%.*", "", text)


def syntax(text):
    stack = []
    depth = 0
    for match in re.finditer(r"\\(?:begin|end)\{([^{}]+)\}|\\.|[{}]", text):
        token, env = match[0], match[1]
        if env:
            if token.startswith(r"\begin"):
                stack.append(env)
            elif not stack or stack.pop() != env:
                yield f"unmatched {token}"
        elif token == "{":
            depth += 1
        elif token == "}":
            depth -= 1
            if depth < 0:
                yield "unexpected closing brace"
                depth = 0
    if depth:
        yield "unclosed brace"
    for env in stack:
        yield f"unclosed environment {env}"


def bib_keys(path, errors):
    text = re.sub(r"(?m)^\s*%.*", "", path.read_text(encoding="utf-8-sig"))
    entries = list(re.finditer(r"(?m)^[ \t]*@(\w+)\s*([{(])", text))
    for i, match in enumerate(entries):
        end = entries[i + 1].start() if i + 1 < len(entries) else len(text)
        entry = text[match.end():end].strip()
        if match[1].lower() in ("comment", "preamble", "string"):
            continue
        key = re.match(r"([^,\s{}()]+)\s*,", entry)
        close = "}" if match[2] == "{" else ")"
        if not key or close not in entry or list(syntax(entry.rsplit(close, 1)[0])):
            errors.append(f"{path.name}: malformed BibTeX entry at line {text.count(chr(10), 0, match.start()) + 1}")
        if key:
            yield key[1]
    if not entries and text.strip():
        errors.append(f"{path.name}: no recognizable BibTeX entries")


def check_tex(root, document, bibliography, errors, warnings):
    seen, active, databases = set(), set(), set()
    labels, keys, cites, refs = Counter(), Counter(), set(), set()
    graphics = [root]

    def resolve(name, suffixes, directories):
        for directory in directories:
            for suffix in suffixes:
                path = local_path(root, str(directory.relative_to(root) / (name + suffix)))
                if path.is_file():
                    return path
        errors.append(f"{document}: missing file {name}")
        return None

    def visit(path):
        if path in active:
            errors.append(f"{document}: circular input {path.name}")
        if path in seen:
            return
        active.add(path)
        seen.add(path)
        text = tex_code(path.read_text(encoding="utf-8-sig"))
        errors.extend(f"{path.name}: {issue}" for issue in syntax(text))
        for group in re.findall(r"\\graphicspath\s*\{((?:\s*\{[^{}]*\}\s*)+)\}", text):
            graphics.extend(local_path(root, item) for item in re.findall(r"\{([^{}]+)\}", group))
        for command, argument in COMMAND.findall(text):
            if any(char in argument for char in "\\#$"):
                warnings.append(f"{path.name}: dynamic argument to \\{command} skipped")
                continue
            values = [part.strip() for part in argument.split(",") if part.strip()]
            if command in ("input", "include"):
                child = resolve(argument, ("", ".tex"), [root, path.parent])
                if child:
                    visit(child)
            elif command == "includegraphics":
                image = resolve(argument, ("", ".pdf", ".png", ".jpg", ".jpeg", ".eps"), graphics)
                if image and not ASSET.fullmatch(image.stem):
                    warnings.append(f"{image.name}: use a name such as fig-01-model_overview.pdf")
            elif command in ("bibliography", "addbibresource"):
                for value in values:
                    database = resolve(value, ("", ".bib"), [root])
                    if database:
                        databases.add(database)
            elif command == "label":
                labels.update(values)
            elif command == "bibitem":
                keys.update(values)
            elif command.endswith("ref"):
                refs.update(values)
            else:
                cites.update(values)
        active.remove(path)

    source = resolve(document, ("",), [root])
    if source:
        visit(source)
    if bibliography:
        configured = local_path(root, bibliography)
        if not configured.is_file():
            errors.append(f"Missing configured bibliography {bibliography}")
        elif databases and configured not in databases:
            errors.append(f"{document}: bibliography differs from {bibliography}")
        elif not databases:
            # Check the configured snapshot even in drafts with no citations yet.
            unused = Counter(bib_keys(configured, errors))
            for key, count in unused.items():
                if count > 1:
                    errors.append(f"{configured.name}: duplicate citation key {key}")
    for database in sorted(databases):
        keys.update(bib_keys(database, errors))
    for kind, counts, used in (("citation", keys, cites - {"*"}), ("label", labels, refs)):
        for key, count in counts.items():
            if count > 1:
                errors.append(f"{document}: duplicate {kind} key {key}")
        for key in sorted(used - counts.keys()):
            errors.append(f"{document}: unresolved {kind} {key}")


def check_markdown(path, errors, warnings):
    lines = markdown.read_text(path).splitlines()
    index = 0
    while index < len(lines):
        if markdown.FENCE.match(lines[index]):
            index, closed = markdown.fence_end(lines, index)
            if not closed:
                errors.append(f"{path.name}: unclosed code fence")
            continue
        index += 1
        for match in markdown.INLINE.finditer(lines[index - 1]):
            for alt, target in markdown.IMAGE.findall(match["image"] or match["label"] or ""):
                target = target.strip("<>")
                if markdown.image_file(target, path.parent):
                    continue
                if markdown.REMOTE.match(target):
                    warnings.append(f"{path.name}:{index}: remote image is not embedded: {target}")
                elif (path.parent / unquote(target)).is_file():
                    errors.append(f"{path.name}:{index}: unsupported image type {target}; use PDF, PNG, or JPEG")
                else:
                    errors.append(f"{path.name}:{index}: missing image {target}")


def check(path, kind, errors, warnings):
    if path.is_file() and path.suffix.lower() == ".md":
        check_markdown(path, errors, warnings)
    if kind == "paper":
        config = load_project_config(path)
        drift = template_drift(config.pinned)
        if drift:
            warnings.append(drift)
        warnings.extend(ignored_rc_files(path))
        if not re.fullmatch(FIELD, path.name):
            warnings.append("Use lowercase English project names with underscores for new projects.")
        for document in (config.main, config.supplementary):
            if document:
                check_tex(path, document, config.bibliography, errors, warnings)
        for folder in ("figures", "tables"):
            directory = path / folder
            if directory.is_dir() and not directory.is_symlink():
                for item in directory.iterdir():
                    if item.is_file() and not item.name.startswith(".") and not ASSET.fullmatch(item.stem):
                        warnings.append(f"{item.name}: use fig-01-model_overview or tab-s01-results")
    elif kind == "review":
        report = reviewer.parse_report(reviewer.read_text(path))
        identity = review_name(path, report)
        if path.stem != identity:
            warnings.append(f"Expected review filename {identity}{path.suffix}")
        for tex in (False, True):
            flags = argparse.Namespace(outdir=None, out=None, no_compile=tex)
            author, editor = destinations(path, identity, flags)
            check_outputs(path, identity, author, editor)
    else:
        if not valid_note(path.stem):
            warnings.append("Use a name such as binding_analysis-20261214.md")
        if path.suffix.lower() == ".tex":
            check_tex(path.parent, path.name, None, errors, warnings)
        else:
            notes.render_source(path, None, None, None)


def main(argv):
    parser = argparse.ArgumentParser(prog="prism doctor", description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=Path.cwd())
    parser.add_argument("--as", dest="kind", choices=("note", "review"))
    args = parser.parse_args(argv)
    path = args.path.expanduser().resolve()
    if not path.exists():
        parser.error(f"Path does not exist: {path}")
    errors, warnings = [], []
    try:
        kind = workflow(path, args.kind)
        check(path, kind, errors, warnings)
        module = {"paper": paper, "review": reviewer, "note": notes}[kind]
        if module.main(["--check-deps"] + ([str(path)] if kind == "paper" else [])):
            errors.append("Missing build dependencies")
    except ReviewInputError as exc:
        errors.append(explain_review_error(exc, path, args.kind))
    except (SystemExit, ValueError, OSError) as exc:
        errors.append(str(exc))
    for message in dict.fromkeys(warnings):
        print(f"Warning: {message}")
    for message in dict.fromkeys(errors):
        print(f"Error: {message}", file=sys.stderr)
    print(f"Checked {path.name}. {len(set(errors))} errors, {len(set(warnings))} warnings.")
    return int(bool(errors))
