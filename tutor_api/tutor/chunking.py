"""Split a lesson's markdown into chunks small enough to embed and retrieve one idea at a time."""

from dataclasses import dataclass

DEFAULT_MAX_CHARS = 700


@dataclass(frozen=True)
class Chunk:
    position: int
    heading: str | None
    content: str


@dataclass(frozen=True)
class _Block:
    kind: str  # "heading", "code" or "text"
    text: str


def _split_blocks(markdown: str) -> list[_Block]:
    """Headings, fenced code and paragraphs, in order. A code fence is never cut."""
    blocks: list[_Block] = []
    paragraph: list[str] = []
    code: list[str] | None = None

    def end_paragraph() -> None:
        if paragraph:
            blocks.append(_Block("text", "\n".join(paragraph)))
            paragraph.clear()

    for line in markdown.splitlines():
        if code is not None:
            code.append(line)
            if line.startswith("```"):
                blocks.append(_Block("code", "\n".join(code)))
                code = None
        elif line.startswith("```"):
            end_paragraph()
            code = [line]
        elif line.startswith("#"):
            end_paragraph()
            blocks.append(_Block("heading", line.strip()))
        elif line.strip():
            paragraph.append(line.rstrip())
        else:
            end_paragraph()
    if code is not None:
        blocks.append(_Block("code", "\n".join(code)))
    end_paragraph()
    return blocks


def chunk_markdown(markdown: str, max_chars: int = DEFAULT_MAX_CHARS) -> list[Chunk]:
    """Pack whole blocks into chunks of at most max_chars.

    A heading starts a new chunk, and a line ending in a colon ("Output is:")
    stays with the code or list it introduces. One block longer than max_chars
    becomes its own chunk.
    """
    chunks: list[Chunk] = []
    current: list[_Block] = []
    heading: str | None = None
    current_heading: str | None = None

    def close() -> None:
        if current:
            content = "\n\n".join(block.text for block in current)
            chunks.append(Chunk(len(chunks), current_heading, content))
            current.clear()

    for block in _split_blocks(markdown):
        if block.kind == "heading":
            if any(existing.kind != "heading" for existing in current):
                close()
            heading = block.text.lstrip("#").strip()
        else:
            size = sum(len(existing.text) + 2 for existing in current) + len(block.text)
            body = [existing for existing in current if existing.kind != "heading"]
            if body and size > max_chars:
                lead_in = None
                if len(body) > 1 and body[-1].kind == "text" and body[-1].text.endswith(":"):
                    lead_in = current.pop()
                close()
                if lead_in is not None:
                    current.append(lead_in)
        if not current:
            current_heading = heading
        current.append(block)
    close()
    return chunks
