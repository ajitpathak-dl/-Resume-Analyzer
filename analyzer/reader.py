"""Turn a PDF, DOCX or TXT file into plain text and a list of its links."""
import re
import unicodedata
from io import BytesIO
from pathlib import Path

import pdfplumber
from docx import Document
from docx.table import Table


class UnreadableFile(Exception):
    """Raised with a message that can be shown to the user."""


def _page_lines(page):
    """Join words into lines. A wide gap means two columns, so the text after it starts a new line."""
    lines, last = [], None
    for word in page.extract_words():
        letter_height = word["bottom"] - word["top"]
        if last and abs(word["bottom"] - last["bottom"]) < 3 and 0 <= word["x0"] - last["x1"] < 2 * letter_height:
            lines[-1] += " " + word["text"]
        else:
            lines.append(word["text"])
        last = word
    return lines


def _read_pdf(data):
    pages, links = [], []
    with pdfplumber.open(BytesIO(data)) as pdf:
        for page in pdf.pages:
            pages.append("\n".join(_page_lines(page)))
            links += [link["uri"] for link in page.hyperlinks if link.get("uri")]
    return "\n".join(pages), links


def _read_docx(data):
    document = Document(BytesIO(data))
    lines = []
    for block in document.iter_inner_content():
        if isinstance(block, Table):
            lines += [" | ".join(cell.text.replace("\n", ", ") for cell in row.cells) for row in block.rows]
        else:
            lines.append(block.text)
    links = [rel.target_ref for rel in document.part.rels.values() if rel.reltype.endswith("/hyperlink")]
    return "\n".join(lines), links


def read_file(name, data):
    """Return (text, links) for a file called `name` that contains the bytes `data`."""
    kind = Path(name).suffix.lower()
    readers = {".pdf": _read_pdf, ".docx": _read_docx,
               ".txt": lambda raw: (raw.decode("utf-8", errors="replace"), [])}
    if kind not in readers:
        raise UnreadableFile("Please use a PDF, DOCX or TXT file.")
    try:
        text, links = readers[kind](data)
    except Exception as error:
        raise UnreadableFile("This file could not be opened. It may be damaged or locked with a password.") from error
    text = unicodedata.normalize("NFKC", text)           # turns joined letters such as "ﬁ" into "fi"
    text = re.sub(r"[\uf000-\uf0ff]|\(cid:\d+\)", "•", text)   # bullet symbols that have no normal character
    if len(text.strip()) < 30:
        raise UnreadableFile("No text was found. This looks like a scanned image, which this tool cannot read.")
    return text, links
