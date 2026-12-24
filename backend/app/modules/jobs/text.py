"""Turns provider HTML into plain, structured text.

Provider markup is untrusted. Nothing from it reaches the browser as HTML: descriptions are stored as text in
which "## " marks a heading and "- " marks a list item.
"""

import html
import re
from html.parser import HTMLParser

_BLOCKS = {"p", "div", "section", "article", "ul", "ol", "table", "tr", "br", "hr", "header", "footer"}
_SKIP = {"script", "style", "noscript", "template", "svg", "iframe"}


class _Extractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lines: list[str] = []
        self._buffer: list[tuple[str, bool]] = []
        self._bold = 0
        self._skip = 0
        self._prefix = ""

    def _flush(self) -> None:
        text = re.sub(r"\s+", " ", "".join(t for t, _ in self._buffer)).strip()
        if text:
            letters = sum(len(t.strip()) for t, _ in self._buffer)
            bold = sum(len(t.strip()) for t, is_bold in self._buffer if is_bold)
            is_heading = not self._prefix and letters and bold / letters > 0.9 and len(text) < 90
            self.lines.append(("## " if is_heading else self._prefix) + text)
        self._buffer = []

    def handle_starttag(self, tag, attrs):
        if tag in _SKIP:
            self._skip += 1
        elif tag in ("b", "strong"):
            self._bold += 1
        elif re.fullmatch(r"h[1-6]", tag):
            self._flush()
            self._prefix = "## "
        elif tag == "li":
            self._flush()
            self._prefix = "- "
        elif tag in _BLOCKS and not (self._prefix == "- " and tag in ("p", "div")):
            self._flush()

    def handle_endtag(self, tag):
        if tag in _SKIP:
            self._skip = max(0, self._skip - 1)
        elif tag in ("b", "strong"):
            self._bold = max(0, self._bold - 1)
        elif tag == "li" or re.fullmatch(r"h[1-6]", tag):
            self._flush()
            self._prefix = ""
        elif tag in _BLOCKS and self._prefix != "- ":
            self._flush()

    def handle_data(self, data):
        if not self._skip:
            self._buffer.append((data, self._bold > 0))

    def text(self) -> str:
        self._flush()
        return "\n".join(self.lines)


def html_to_text(markup: str) -> str:
    """Convert HTML (escaped once or twice, as some feeds do) to structured text."""
    if "&lt;" in markup and "<" not in markup:
        markup = html.unescape(markup)
    parser = _Extractor()
    parser.feed(markup)
    parser.close()
    return parser.text()


_BULLET = re.compile(r"^\s*(?:[•●▪◦‣*·–-]|\d+[.)])\s+")


def plain_to_text(value: str) -> str:
    """Normalise a plain-text description: detect bullets and short heading-like lines."""
    lines: list[str] = []
    for raw in value.replace("\r", "").replace("\xa0", " ").split("\n"):
        line = re.sub(r"\s+", " ", raw).strip()
        if not line:
            continue
        if _BULLET.match(raw):
            lines.append("- " + _BULLET.sub("", raw).strip())
        elif len(line) < 70 and (line.endswith(":") or (line.isupper() and len(line) > 3)):
            lines.append("## " + line.rstrip(":"))
        else:
            lines.append(line)
    return "\n".join(lines)


def best_text(markup: str, plain: str) -> str:
    """Prefer HTML, because it carries headings and lists. Without any tags the plain text is the better source."""
    return html_to_text(markup) if re.search(r"<\w+|&lt;\w+", markup) else plain_to_text(plain or markup)
