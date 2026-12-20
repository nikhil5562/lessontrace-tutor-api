from tutor.chunking import chunk_markdown
from tutor.course_loader import LessonRecord

LESSON = """## Loops

A loop repeats work.

### Example

Run this:

```python
for n in [1, 2]:

    print(n)
```

It prints two lines.
"""


def test_a_heading_starts_a_new_chunk_and_is_recorded_on_it() -> None:
    chunks = chunk_markdown(LESSON)

    assert [(chunk.position, chunk.heading) for chunk in chunks] == [(0, "Loops"), (1, "Example")]
    assert chunks[0].content == "## Loops\n\nA loop repeats work."
    assert chunks[1].content.startswith("### Example\n\nRun this:")


def test_a_code_block_is_never_cut_even_when_it_contains_blank_lines_or_is_too_long() -> None:
    code = "```python\nfor n in [1, 2]:\n\n    print(n)\n```"

    chunks = chunk_markdown(LESSON, max_chars=20)

    assert code in [chunk.content for chunk in chunks]


def test_a_hash_inside_code_is_a_comment_not_a_heading() -> None:
    chunks = chunk_markdown("## Notes\n\n```python\n# not a heading\nx = 1\n```")

    assert len(chunks) == 1
    assert chunks[0].heading == "Notes"


def test_a_chunk_that_would_be_too_long_is_split_between_blocks() -> None:
    paragraphs = ["First " + "a" * 50, "Second " + "b" * 50, "Third " + "c" * 50]

    chunks = chunk_markdown("\n\n".join(paragraphs), max_chars=130)

    assert [chunk.content for chunk in chunks] == [
        paragraphs[0] + "\n\n" + paragraphs[1],
        paragraphs[2],
    ]
    assert [chunk.heading for chunk in chunks] == [None, None]


def test_a_line_ending_in_a_colon_moves_with_the_block_it_introduces() -> None:
    markdown = "Intro " + "a" * 60 + "\n\nOutput is:\n\n```text\n" + "b" * 60 + "\n```"

    chunks = chunk_markdown(markdown, max_chars=100)

    assert chunks[0].content.startswith("Intro")
    assert chunks[1].content.startswith("Output is:\n\n```text")


def test_a_later_chunk_keeps_the_heading_of_its_section() -> None:
    markdown = "## Scope\n\n" + "a" * 80 + "\n\n" + "b" * 80

    chunks = chunk_markdown(markdown, max_chars=100)

    assert [chunk.heading for chunk in chunks] == ["Scope", "Scope"]


def test_empty_text_gives_no_chunks() -> None:
    assert chunk_markdown("") == []
    assert chunk_markdown("\n\n  \n") == []


def test_every_real_lesson_is_chunked_without_losing_text(
    course_records: list[LessonRecord],
) -> None:
    for record in course_records:
        chunks = chunk_markdown(record.body_markdown)

        assert [chunk.position for chunk in chunks] == list(range(len(chunks)))
        assert all(len(chunk.content) <= 700 for chunk in chunks), record.concept_id
        assert all(chunk.content.count("```") % 2 == 0 for chunk in chunks), record.concept_id
        rebuilt = "\n\n".join(chunk.content for chunk in chunks)
        assert rebuilt.split() == record.body_markdown.split(), record.concept_id
