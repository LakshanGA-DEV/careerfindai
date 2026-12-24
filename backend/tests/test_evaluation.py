"""Keeps measured quality from slipping. The numbers come from evaluation/datasets.py."""

import re

import pytest

from app.data.interview_bank import ALL_QUESTIONS, SYSTEM_DESIGN, TECHNICAL
from app.data.interview_traps import TRAPS
from app.modules.interviews.evaluate import evaluate_knowledge
from app.modules.interviews.service import _rubric
from evaluation.run import answer_ranking, disguised_answers, skill_extraction, years_reading


def test_skill_extraction_quality():
    result = skill_extraction()
    assert result["precision"] >= 0.95 and result["recall"] >= 0.95 and result["required_or_preferred_accuracy"] >= 0.95, result


def test_answer_review_orders_answers_like_a_person():
    assert answer_ranking()["accuracy"] >= 0.9


def test_years_are_read_correctly():
    result = years_reading()
    assert result["accuracy"] >= 0.95, result["mistakes"]


def test_keyword_lists_denials_and_empty_talk_are_not_rewarded():
    result = disguised_answers()
    assert result["caught"] >= result["answers"] - 1, result["scores"]


@pytest.mark.parametrize("key,pattern,wrong", [(key, pattern, wrong) for key, traps in TRAPS.items() for pattern, _, wrong in traps])
def test_every_misconception_is_caught(key, pattern, wrong):
    assert key in ALL_QUESTIONS and re.search(pattern, wrong.lower())


@pytest.mark.parametrize("question", [*TECHNICAL, *SYSTEM_DESIGN], ids=lambda q: q.key)
def test_model_answers_are_praised_and_never_corrected(question):
    result = evaluate_knowledge(question.model, _rubric(question))
    assert result["score"] >= 65 and not result["feedback"]["incorrect"], result
