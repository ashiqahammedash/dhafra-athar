import json
import pytest

from app.services.smart_suggestions_service import (
    parse_smart_suggestions
)


def valid_suggestion(priority="medium"):

    return {
        "title": "Review customer requests",
        "category": "recover",
        "priority": priority,
        "why": "Some requests remain unfulfilled.",
        "action": "Check alternative local providers."
    }


def test_valid_structured_response():

    result = parse_smart_suggestions(json.dumps({
        "summary": "Review business opportunities.",
        "suggestions": [valid_suggestion()]
    }))

    assert len(result["suggestions"]) == 1
    assert result["suggestions"][0]["category"] == "recover"


def test_high_priority_first():

    result = parse_smart_suggestions(json.dumps({
        "summary": "Review opportunities.",
        "suggestions": [
            valid_suggestion("low"),
            valid_suggestion("high"),
            valid_suggestion("medium")
        ]
    }))

    assert [
        item["priority"]
        for item in result["suggestions"]
    ] == ["high", "medium", "low"]


def test_invalid_json_rejected():

    with pytest.raises(ValueError):
        parse_smart_suggestions("Invalid AI response")


def test_empty_suggestions_rejected():

    with pytest.raises(ValueError):
        parse_smart_suggestions(json.dumps({
            "summary": "No suggestions.",
            "suggestions": []
        }))


def test_invalid_category_rejected():

    item = valid_suggestion()
    item["category"] = "unknown"

    with pytest.raises(ValueError):
        parse_smart_suggestions(json.dumps({
            "summary": "Review opportunities.",
            "suggestions": [item]
        }))


def test_maximum_four_suggestions():

    result = parse_smart_suggestions(json.dumps({
        "summary": "Review opportunities.",
        "suggestions": [
            valid_suggestion() for _ in range(6)
        ]
    }))

    assert len(result["suggestions"]) == 4
