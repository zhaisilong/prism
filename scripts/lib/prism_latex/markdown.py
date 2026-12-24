"""Shared Markdown to LaTeX rendering for notes and peer reviews.

Workflow templates load ``PACKAGES`` and define ``\\codepath`` and the ``P`` and
``Y`` column types. Heading commands are passed in by each workflow; one that
embeds images also defines ``\\markdownimage``.
"""
from __future__ import annotations

import codecs
import re
import string
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote, unquote

PACKAGES = ("tabularx.sty", "booktabs.sty", "longtable.sty", "amsmath.sty", "amssymb.sty")
IMAGE_SUFFIXES = (".pdf", ".png", ".jpg", ".jpeg")
MAX_DEPTH = 4  # LaTeX allows four nested lists of one kind

LATEX_ESCAPE = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}
SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁽⁾ⁿ˒", "0123456789+-()n,")
SUBSCRIPTS = str.maketrans("₀₁₂₃₄₅₆₇₈₉₊₋₍₎", "0123456789+-()")
SCRIPT_RUN = re.compile("(?P<super>[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁽⁾ⁿ˒]+)|[₀₁₂₃₄₅₆₇₈₉₊₋₍₎]+")

IMAGE = re.compile(r"!\[([^\]]*)\]\(\s*(<[^>]+>|(?:[^()]|\([^()]*\))+?)(?:\s+\"[^\"]*\")?\s*\)")
REMOTE = re.compile(r"[a-zA-Z][\w+.-]*:")
# Emphasis markers must hug their text and must not sit inside a Latin word or
# number, so p*, **p < 0.01, HLA-A*02:01 and snake_case stay literal.
INLINE = re.compile(
    r"(?P<escaped>\\[*_`~\[\]!#])"
    r"|(?P<image>!\[[^\]]*\]\((?:[^()]|\([^()]*\))+\))"
    r"|\[(?P<label>(?:!\[[^\]]*\]\([^)]*\)|[^\]])+)\]\((?P<target>[^)\s]+)\)"
    r"|`(?P<code>[^`]+)`"
    r"|(?P<math>\$\$[^$]+?\$\$|\$[^$\n]+?\$)"
    r"|(?P<cite>\\(?:auto|paren|text)?cite\{[^}]+\})"
    r"|<(?P<autolink>https?://[^\s<>]+)>"
    r"|(?P<url>https?://[^\s<>)\]，。；、）]+)"
    r"|(?<![A-Za-z0-9*\\])\*\*\*(?=\S)(?P<both>[^*]+?)(?<=\S)\*\*\*(?![A-Za-z0-9*])"
    r"|\*\*(?=[^\s*])(?P<bold>.+?)(?<=[^\s*])\*\*(?!\*)"
    r"|(?<!\w)__(?=\S)(?P<bold2>.+?)(?<=\S)__(?!\w)"
    r"|(?<![A-Za-z0-9*\\])\*(?=[^\s*])(?P<italic>[^*]+?)(?<=\S)\*(?![A-Za-z0-9*])"
    r"|(?<!\w)_(?=[^\s_])(?P<italic2>[^_]+?)(?<=\S)_(?!\w)"
)
FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})([^`]*)$")
ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(\S.*)$")
RULE = re.compile(r"\s*(-{3,}|\*{3,}|_{3,})\s*")
QUOTE = re.compile(r"^\s*>\s?(.*)$")
TEX_HEADING = re.compile(r"^\s*\\(section|subsection|subsubsection)\*?\{(.+)\}\s*$")
MARKDOWN_HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.+?)\s*$")


def read_text(path: Path) -> str:
    """Read UTF-8, or UTF-16 with a byte order mark.

    Other encodings are refused. A wrong guess garbles Chinese headings, and an
    unrecognized confidential heading would put editor comments in the author report.
    """
    data = path.read_bytes()
    encoding = "utf-16" if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)) else "utf-8"
    try:
        text = data.decode(encoding)
    except UnicodeDecodeError as exc:
        raise SystemExit(
            f"{path.name} is not UTF-8 text. Save it as UTF-8 in your editor, or convert it from its "
            "actual encoding, for example: iconv -f GB18030 -t UTF-8 OLD > NEW"
        ) from exc
    text = text.replace("\r\n", "\n").replace("\r", "\n")  # as in text mode
    return text.replace("\ufeff", "").replace("\ufffc", "").replace("\x00", "").replace("\xa0", " ")


def latex_escape(text: str) -> str:
    return "".join(LATEX_ESCAPE.get(char, char) for char in text)


def escape_text(text: str) -> str:
    """Escape prose and typeset Unicode superscripts and subscripts."""
    output, pos = [], 0
    for match in SCRIPT_RUN.finditer(text):
        output.append(latex_escape(text[pos:match.start()]))
        command, digits = (r"\textsuperscript", SUPERSCRIPTS) if match["super"] else (r"\textsubscript", SUBSCRIPTS)
        output.append(command + "{" + match[0].translate(digits) + "}")
        pos = match.end()
    output.append(latex_escape(text[pos:]))
    return "".join(output)


def escape_table_text(text: str) -> str:
    """Escape one table cell and allow breaks inside long identifiers."""
    text = re.sub(r"(?<=[_/])|(?<=-)(?!\d)", "\0", text)
    return escape_text(text).replace("\0", r"\allowbreak{}")


def render_code(text: str) -> str:
    return r"\codepath{" + "".join(
        latex_escape(char) + (r"\allowbreak{}" if char in "/._-:=+,&;@#" else "") for char in text
    ) + "}"


def safe_url(url: str) -> str:
    """Escape a link target so that it also works inside headings, table cells and other arguments."""
    url = url.replace("\\", "/").replace("{", "%7B").replace("}", "%7D")
    return url.replace("%", r"\%").replace("#", r"\#")


def image_file(target: str, directory: Path) -> Path | None:
    """Resolve a local Markdown image target; None when it cannot be embedded."""
    target = target.strip().strip("<>")
    if REMOTE.match(target):
        return None
    for name in dict.fromkeys((target, unquote(target))):
        path = directory / name
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES:
            return path.resolve()
    return None


def pipe_row(line: str) -> list[str]:
    return [cell.strip().replace(r"\|", "|")
            for cell in re.split(r"(?<!\\)\|", line.strip().removeprefix("|").removesuffix("|"))]


def is_table(lines: list[str], index: int) -> bool:
    if index + 1 >= len(lines) or "|" not in lines[index] or "|" not in lines[index + 1]:
        return False
    return all(re.fullmatch(r":?-{3,}:?", cell) for cell in pipe_row(lines[index + 1]))


def column_spec(count: int) -> str:
    if count <= 1:
        return "Y"
    if count == 2:
        return r"P{0.32\linewidth}Y"
    if count == 3:
        return r"P{0.24\linewidth}YY"
    if count == 6:
        return r"P{0.08\linewidth}P{0.23\linewidth}YYYY"
    if count >= 8:
        return r"P{0.10\linewidth}P{0.07\linewidth}" + "Y" * (count - 2)
    return r"P{0.20\linewidth}" + "Y" * (count - 1)


def guard(text: str) -> str:
    r"""Keep a leading ``[`` or ``*`` from being read as an argument of \item or \\."""
    return "{}" + text if text.startswith(("[", "*")) else text


def indent_of(line: str) -> int:
    return len(line) - len(line.lstrip())


@dataclass
class Renderer:
    """Render Markdown blocks with one workflow's heading commands and options."""
    headings: tuple[str, str, str]
    citations: bool = False  # pass raw \cite commands through
    # Recognize a heading without Markdown marks. The flag tells whether the line stands alone.
    plain_heading: Callable[[str, bool], str | None] | None = None
    image: Callable[[str], str | None] | None = None  # map a target to an embeddable file name

    def inline(self, text: str, escape: Callable[[str], str] = escape_text) -> str:
        output, pos = [], 0
        for match in INLINE.finditer(text):
            output.append(escape(text[pos:match.start()]))
            pos = match.end()
            kind, value = next((k, v) for k, v in match.groupdict().items() if v is not None)
            if kind == "escaped":
                output.append(escape(value[1:]))
            elif kind == "image":
                output.append(self.picture(value))
            elif kind == "label":
                output.append(r"\href{" + safe_url(quote(match["target"], safe=string.punctuation)) + "}{" + self.inline(value, escape) + "}")
            elif kind == "code":
                output.append(render_code(value))
            elif kind == "math":
                output.append(value)
            elif kind == "cite":
                output.append(value if self.citations else escape(value))
            elif kind == "autolink":
                output.append(r"\url{" + safe_url(value) + "}")
            elif kind == "url":
                url = value.rstrip(".,;:!?")
                output.append(r"\url{" + safe_url(url) + "}" + escape(value[len(url):]))
            else:
                body = self.inline(value, escape)
                if kind in ("italic", "italic2", "both"):
                    body = r"\emph{" + body + "}"
                if kind in ("bold", "bold2", "both"):
                    body = r"\textbf{" + body + "}"
                output.append(body)
        output.append(escape(text[pos:]))
        return "".join(output)

    def picture(self, source: str, *, block: bool = False) -> str:
        alt, target = IMAGE.fullmatch(source).groups()
        name = self.image(target) if self.image else None
        if name is None:
            return escape_text(f"[Image: {alt or target.strip('<>')}]")
        graphic = r"\markdownimage{" + name + "}"
        if not block:
            return graphic
        caption = rf"\par\smallskip{{\small {self.inline(alt)}\par}}" if alt.strip() else ""
        return "\\begin{center}\n" + graphic + caption + "\n\\end{center}"

    def blocks(self, text: str | list[str], depth: int = 0) -> str:
        lines = text.expandtabs(4).splitlines() if isinstance(text, str) else text
        output: list[str] = []
        i = 0
        while i < len(lines):
            line = lines[i]
            if not line.strip() or RULE.fullmatch(line):
                i += 1
            elif FENCE.match(line):
                block, i = self.fence(lines, i)
                output.append(block)
            elif is_table(lines, i):
                block, i = self.table(lines, i)
                output.append(block)
            elif heading := self.heading(lines, i, depth):
                output.append(heading)
                i += 1
            elif QUOTE.match(line):
                quoted = []
                while i < len(lines) and (match := QUOTE.match(lines[i])):
                    quoted.append(match[1])
                    i += 1
                body = self.blocks(quoted, depth + 1) or r"\strut"
                output.append("\\begin{quote}\n" + body + "\n\\end{quote}" if depth < MAX_DEPTH else body)
            elif ITEM.match(line):
                block, i = self.items(lines, i, depth)
                output.append(block)
            else:
                paragraph = [line.strip()]
                i += 1
                while i < len(lines) and not self.starts_block(lines, i, depth):
                    paragraph.append(lines[i].strip())
                    i += 1
                joined = " ".join(paragraph)
                output.append(self.picture(joined, block=True) if IMAGE.fullmatch(joined) else self.inline(joined))
        return "\n\n".join(output).strip()

    def heading(self, lines: list[str], index: int, depth: int = 0) -> str | None:
        line = lines[index]
        alone = not any(item.strip() for item in (*lines[max(index - 1, 0):index], *lines[index + 1:index + 2]))
        if match := MARKDOWN_HEADING.match(line):
            level, title = max(len(match[1]) - 2, 0), match[2]
        elif match := TEX_HEADING.match(line):
            level, title = match[1].count("sub"), match[2]
        elif depth == 0 and self.plain_heading and not ITEM.match(line) and (title := self.plain_heading(line, alone)):
            level = 0
        else:
            return None
        return "\\" + self.headings[min(level, 2)] + "{" + self.inline(title) + "}"

    def starts_block(self, lines: list[str], index: int, depth: int) -> bool:
        line = lines[index]
        return bool(not line.strip() or FENCE.match(line) or ITEM.match(line) or RULE.fullmatch(line)
                    or QUOTE.match(line) or is_table(lines, index) or self.heading(lines, index, depth)
                    or IMAGE.fullmatch(line.strip()))

    def fence(self, lines: list[str], index: int) -> tuple[str, int]:
        end, closed = fence_end(lines, index)
        indent = indent_of(lines[index])
        body = [line[min(indent, indent_of(line)):].replace(r"\end{verbatim}", r"\end {verbatim}")
                for line in lines[index + 1:end - 1 if closed else end]]
        return "\n".join((r"\begin{verbatim}", *body, r"\end{verbatim}")), end

    def table(self, lines: list[str], index: int) -> tuple[str, int]:
        header, rows = pipe_row(lines[index]), []
        index += 2
        while index < len(lines) and "|" in lines[index]:
            rows.append(pipe_row(lines[index]))
            index += 1
        count = max(map(len, [header, *rows]))

        def render(row: list[str], bold: bool = False) -> str:
            cells = [self.inline(cell, escape_table_text) for cell in row] + [""] * (count - len(row))
            return guard(" & ".join(rf"\textbf{{{cell}}}" if bold else cell for cell in cells)) + r" \\"

        head, body = render(header, bold=True), [render(row) for row in rows]
        size = r"\scriptsize" if count >= 8 else r"\footnotesize" if count >= 6 else r"\small"
        setup = [size, rf"\setlength{{\tabcolsep}}{{{'2pt' if count >= 6 else '4pt'}}}"]
        if len(rows) >= 20 and count <= 5:
            spec = rf"P{{{0.94 / count:.3f}\linewidth}}" * count
            output = [r"\begingroup", *setup, rf"\begin{{longtable}}{{@{{}}{spec}@{{}}}}",
                      r"\toprule", head, r"\midrule", r"\endfirsthead",
                      r"\toprule", head, r"\midrule", r"\endhead",
                      *body, r"\bottomrule", r"\end{longtable}", r"\endgroup"]
        else:
            output = [r"\begin{center}", *setup,
                      rf"\begin{{tabularx}}{{\linewidth}}{{@{{}}{column_spec(count)}@{{}}}}",
                      r"\toprule", head, r"\midrule", *body, r"\bottomrule", r"\end{tabularx}", r"\end{center}"]
        return "\n".join(output), index

    def items(self, lines: list[str], index: int, depth: int) -> tuple[str, int]:
        """Render one list; content indented by two or more columns belongs to its item."""
        base, marker, _ = ITEM.match(lines[index]).groups()
        inner = len(base) + 2
        ordered = marker[0].isdigit()
        environment = "enumerate" if ordered else "itemize"
        nested = depth < MAX_DEPTH - 1
        output = [rf"\begin{{{environment}}}"]

        def sibling(line: str) -> re.Match | None:
            match = ITEM.match(line)
            if not match or not nested:  # the deepest level flattens every remaining item
                return match
            return match if match[2][0].isdigit() == ordered and len(match[1]) < inner else None

        while index < len(lines) and (match := sibling(lines[index])):
            content, widths = [match[3]], []
            index += 1
            while index < len(lines):
                line = lines[index]
                if not line.strip():
                    following = next((item for item in lines[index:] if item.strip()), "")
                    if indent_of(following) < inner or sibling(following):
                        break
                    content.append("")
                    index += 1
                elif indent_of(line) >= inner and not sibling(line):
                    widths.append(indent_of(line))
                    end = fence_end(lines, index)[0] if FENCE.match(line) else index + 1
                    content.extend(lines[index:end])
                    index = end
                elif self.starts_block(lines, index, depth):
                    break
                else:
                    content.append(line.strip())  # lazy continuation
                    index += 1
            width = min(widths, default=0)
            content[1:] = [line[min(width, indent_of(line)):] for line in content[1:]]
            label = f"[{match[2]}]" if match[2][0].isdigit() else ""
            output.append(rf"\item{label} " + guard(self.blocks(content, depth + 1)))
            while index < len(lines) and not lines[index].strip():
                following = next((item for item in lines[index:] if item.strip()), "")
                if not sibling(following):
                    break
                index += 1
        output.append(rf"\end{{{environment}}}")
        return "\n\n".join(output), index


def fence_end(lines: list[str], index: int) -> tuple[int, bool]:
    """Return the index after a fenced block and whether the fence is closed."""
    marker = FENCE.match(lines[index])[2]
    closing = re.compile(rf"\s*{re.escape(marker[0])}{{{len(marker)},}}\s*")
    for i in range(index + 1, len(lines)):
        if closing.fullmatch(lines[i]):
            return i + 1, True
    return len(lines), False
