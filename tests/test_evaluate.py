import pytest

from attest.crosswalk.evaluate import recall_at_k

SG = ["1.1", "1.2"]
SUB = ["A", "B", "C"]
KEY = {"1.1": {"A"}, "1.2": {"C"}}
# 1.1 ranks A first (hit at k=1); 1.2 ranks C last (hit only at k=3)
SCORES = [[0.9, 0.5, 0.1],
          [0.8, 0.6, 0.2]]


@pytest.mark.parametrize("k, expected", [(1, 0.5), (2, 0.5), (3, 1.0)])
def test_recall_counts_safeguards_with_any_correct_answer_in_top_k(k, expected):
    assert recall_at_k(SCORES, SG, SUB, KEY, k) == expected


def test_one_of_several_correct_answers_is_enough():
    key = {"1.1": {"B", "A"}, "1.2": {"B"}}
    assert recall_at_k(SCORES, SG, SUB, key, 1) == 0.5
