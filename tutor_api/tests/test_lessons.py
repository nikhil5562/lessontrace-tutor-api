import pytest
from fastapi.testclient import TestClient

from tutor.course_loader import LessonRecord

pytestmark = pytest.mark.usefixtures("course")


def test_list_lessons_returns_the_whole_course_in_order(
    client: TestClient, course_records: list[LessonRecord]
) -> None:
    response = client.get("/lessons")

    assert response.status_code == 200
    lessons = response.json()
    assert [lesson["concept_id"] for lesson in lessons] == [
        record.concept_id for record in course_records
    ]
    assert lessons[0] == {
        "concept_id": "variables",
        "title": "Values, names and output",
        "unit_id": "fundamentals",
        "unit_title": "Programming fundamentals with Python",
        "position": 0,
        "prerequisites": [],
    }


def test_list_lessons_filters_by_unit(client: TestClient) -> None:
    response = client.get("/lessons", params={"unit": "loops"})

    assert response.status_code == 200
    assert [lesson["concept_id"] for lesson in response.json()] == [
        "for_loop",
        "range",
        "while_loop",
        "loop_lists",
        "loop_if_else",
        "break",
        "continue",
        "nested_loops",
        "inner_break",
    ]


def test_list_lessons_for_an_unknown_unit_is_empty(client: TestClient) -> None:
    response = client.get("/lessons", params={"unit": "no-such-unit"})

    assert response.status_code == 200
    assert response.json() == []


def test_get_lesson_returns_the_body_and_its_sources(client: TestClient) -> None:
    response = client.get("/lessons/for_loop")

    assert response.status_code == 200
    lesson = response.json()
    assert lesson["title"] == "One item at a time: for loops"
    assert lesson["course_version"] == "python-fundamentals-v2"
    assert lesson["prerequisites"] == [
        "variables",
        "arithmetic",
        "strings",
        "lists",
        "list_mutation",
    ]
    assert lesson["body_markdown"].startswith("## One item at a time: `for` loops")
    assert lesson["sources"] == [
        {
            "anchor_id": "hub-python-control-flow-0001",
            "title": "Python · Official control-flow reference",
            "url": "https://docs.python.org/3/tutorial/controlflow.html#for-statements",
            "heading": "4.2. for Statements",
            "quote": "Python’s for statement iterates over the items of any sequence",
        }
    ]


def test_get_lesson_is_404_for_an_unknown_concept(client: TestClient) -> None:
    response = client.get("/lessons/no_such_concept")

    assert response.status_code == 404
    assert response.json() == {"detail": "No lesson has that concept_id."}
