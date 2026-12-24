"""Shapes that model output must satisfy before anything else may use it."""

import re
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

_URL = re.compile(r"https?://|www\.", re.I)


def _no_links(value: str) -> str:
    """Generated links cannot be trusted. Real resources always come from the catalogue."""
    if _URL.search(value):
        raise ValueError("generated text must not contain links")
    return value.strip()


Text = Annotated[str, Field(min_length=1, max_length=1200), AfterValidator(_no_links)]
ShortText = Annotated[str, Field(min_length=1, max_length=300), AfterValidator(_no_links)]
Percent = Annotated[int, Field(ge=0, le=100)]


class AnswerReview(BaseModel):
    correctness: Percent
    reasoning: Percent
    communication: Percent
    practical: Percent
    strengths: list[ShortText] = Field(max_length=5)
    missing: list[ShortText] = Field(max_length=6)
    incorrect: list[ShortText] = Field(max_length=5)
    improved_answer: Text


class GeneratedPoint(BaseModel):
    label: ShortText
    keywords: list[Annotated[str, Field(min_length=2, max_length=40)]] = Field(min_length=1, max_length=8)


class GeneratedQuestion(BaseModel):
    prompt: Annotated[str, Field(min_length=20, max_length=500), AfterValidator(_no_links)]
    points: list[GeneratedPoint] = Field(min_length=3, max_length=6)
    model_answer: Text
    follow_up: ShortText


class LessonHelp(BaseModel):
    explanation: Text
    example: Text
    check_yourself: list[ShortText] = Field(min_length=1, max_length=3)
