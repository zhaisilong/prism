"""Read a Word review draft in document order, without losing or repeating text."""
from __future__ import annotations

import re
from pathlib import Path

from .review_parser import is_structural_line, parse_metadata_line, split_label_value

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MATH_TEXT = "{http://schemas.openxmlformats.org/officeDocument/2006/math}t"
# python-docx returns only text that sits directly inside these elements.
READABLE = {W + name for name in ("document", "body", "tbl", "tr", "tc", "p", "hyperlink", "r")}
TRACKED = {W + name for name in ("ins", "moveFrom", "moveTo")}
CHINESE_DIGITS = "〇一二三四五六七八九"


def check_readable(body) -> None:
    """Stop when python-docx would skip text, because a lost heading can also change the audience."""
    for element in body.iter(W + "t", MATH_TEXT, W + "footnoteReference", W + "endnoteReference"):
        note = element.tag.endswith("Reference")
        if not note and not (element.text or "").strip():
            continue
        parents = {parent.tag for parent in element.iterancestors()}
        if parents & TRACKED:
            raise SystemExit("The Word draft has tracked insertions. Accept or reject all changes in Word, then build again.")
        if note:
            raise SystemExit("The Word draft has a footnote or endnote, which Prism cannot read. Move it into the text.")
        if not parents <= READABLE:
            raise SystemExit(
                f'Prism cannot read "{element.text.strip()[:60]}" in the Word draft, because it sits in an equation, '
                "a text box, a content control or a similar object. Paste it as ordinary text."
            )


def roman(number: int) -> str:
    output = ""
    for value, digits in ((1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"),
                          (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        output += digits * (number // value)
        number %= value
    return output


def format_number(number: int, style: str) -> str:
    if style in ("lowerLetter", "upperLetter") and number > 0:
        text = chr(ord("a") + (number - 1) % 26) * ((number - 1) // 26 + 1)  # as in Word: z, aa, bb
    elif style in ("lowerRoman", "upperRoman"):
        text = roman(number)
    elif style.startswith(("chinese", "ideograph", "taiwanese", "japaneseCounting")) and 0 < number < 100:
        tens, ones = divmod(number, 10)
        text = (CHINESE_DIGITS[tens] if tens > 1 else "") + ("十" if tens else "") + (CHINESE_DIGITS[ones] if ones else "")
    else:
        text = str(number)
    return text.upper() if style.startswith("upper") else text


class Numbering:
    """Rebuild the automatic list markers, which Word does not store as text."""

    def __init__(self, document) -> None:
        self.root = next((relation.target_part.element for relation in document.part.rels.values()
                          if relation.reltype.endswith("/numbering")), None)
        self.counters: dict[str, dict[int, int]] = {}
        self.started: set[tuple[str, int]] = set()

    def find(self, path: str):
        return self.root.find(path) if self.root is not None else None

    def levels(self, number: str) -> tuple[str, dict[int, tuple[int, str, str, str]]]:
        """Return the abstract list and its {level: (start, format, text, paragraph style)}."""
        reference = self.find(f"{W}num[@{W}numId='{number}']/{W}abstractNumId")
        if reference is None:
            return "", {}
        abstract = reference.get(W + "val")
        found = {}
        for level in [*self.root.iterfind(f"{W}abstractNum[@{W}abstractNumId='{abstract}']/{W}lvl"),
                      *self.root.iterfind(f"{W}num[@{W}numId='{number}']/{W}lvlOverride/{W}lvl")]:
            def value(name: str, default: str = "") -> str:
                child = level.find(W + name)
                return default if child is None else child.get(W + "val", default)
            found[int(level.get(W + "ilvl"))] = (int(value("start", "1")), value("numFmt", "decimal"), value("lvlText"), value("pStyle"))
        return abstract, found

    def marker(self, paragraph) -> tuple[int, str] | None:
        number = level = style_id = None
        sources = [(paragraph._p.pPr, None)]
        style = paragraph.style
        while style is not None:
            sources.append((style.element.pPr, style.style_id))
            style = style.base_style
        for properties, source_style in sources:
            numbering = None if properties is None else properties.numPr
            if numbering is None:
                continue
            if level is None and numbering.ilvl is not None:
                level = numbering.ilvl.val
            if numbering.numId is not None:
                number, style_id = str(numbering.numId.val), source_style
                break
        if number in (None, "0"):
            return None
        abstract, levels = self.levels(number)
        if level is None:
            level = next((key for key, item in levels.items() if style_id and item[3] == style_id), 0)
        if level not in levels:
            return None
        counters = self.counters.setdefault(abstract, {})
        restart = self.find(f"{W}num[@{W}numId='{number}']/{W}lvlOverride[@{W}ilvl='{level}']/{W}startOverride")
        if restart is not None and (number, level) not in self.started:
            counters[level] = int(restart.get(W + "val")) - 1
        self.started.add((number, level))
        counters[level] = counters.get(level, levels[level][0] - 1) + 1
        for deeper in [key for key in counters if key > level]:
            del counters[deeper]
        if levels[level][1] == "bullet":
            return level, "-"

        def count(match: re.Match) -> str:
            index = int(match[1]) - 1
            start, number_format = levels.get(index, (1, "decimal"))[:2]
            return format_number(counters.get(index, start), number_format)

        text = re.sub(r"%([1-9])", count, levels[level][2]).strip()
        if simple := re.fullmatch(r"[(（]?(\d+)[)）.．、]?", text):
            text = f"{simple[1]}."  # the form that Prism reads as a numbered point
        return (level, text) if text else None


def read_docx(path: Path) -> str:
    try:
        from docx import Document
        from docx.table import Table
    except ImportError as exc:
        raise SystemExit("DOCX input requires python-docx. Run uv sync with Python 3.13.") from exc

    document = Document(path)
    check_readable(document.element.body)
    numbering = Numbering(document)
    parts: list[str] = []
    seen = set()  # merged cells appear once per row and column that they span

    def add_paragraph(paragraph) -> None:
        marker = numbering.marker(paragraph)
        lines = [line.strip() for line in paragraph.text.splitlines() if line.strip()]
        # Markers would hide a section heading or a private label from the parser.
        if not lines or marker is None or is_structural_line(lines[0]):
            parts.extend(lines)
            return
        level, text = marker
        indent = "    " * level if re.fullmatch(r"-|\d+\.", text) else ""
        parts.append(f"{indent}{text} {lines[0]}")
        parts.extend(line if is_structural_line(line) else f"{indent}   {line}" for line in lines[1:])

    def metadata_pair(cells) -> str | None:
        if len(cells) != 2 or cells[0]._tc is cells[1]._tc or split_label_value(cells[0].text):
            return None
        pair = f"{cells[0].text.strip().rstrip(':：')}: {cells[1].text.strip()}"
        return pair if parse_metadata_line(pair) and "\n" not in pair else None

    def extract(container) -> None:
        for block in container.iter_inner_content():
            if not isinstance(block, Table):
                add_paragraph(block)
                continue
            for row in block.rows:
                cells = row.cells
                if pair := metadata_pair(cells):
                    parts.append(pair)
                    continue
                for cell in cells:
                    if cell._tc not in seen:
                        seen.add(cell._tc)
                        extract(cell)

    extract(document)
    return "\n\n".join(parts)
