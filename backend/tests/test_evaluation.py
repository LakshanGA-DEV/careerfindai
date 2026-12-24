"""Keeps measured quality from slipping. The numbers come from evaluation/datasets.py."""

from evaluation.run import answer_ranking, skill_extraction


def test_skill_extraction_quality():
    result = skill_extraction()
    assert result["precision"] >= 0.9 and result["recall"] >= 0.9 and result["required_or_preferred_accuracy"] >= 0.9, result


def test_answer_review_orders_answers_like_a_person():
    assert answer_ranking()["accuracy"] >= 0.9
