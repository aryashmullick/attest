"""The suggester's helpers, tested with hand-made scores (no Ollama, no CSA workbook)."""
from attest.crosswalk.suggest import is_close_call, load_controls, load_mapped, table, top_controls

CC = ["CC-01", "CC-02", "CC-03", "CC-04"]


def test_top_controls_best_first_with_scores():
    assert top_controls([0.1, 0.9, 0.5, 0.7], CC) == [("CC-02", 0.9), ("CC-04", 0.7), ("CC-03", 0.5)]


def test_top_controls_respects_k():
    assert [cc for cc, _ in top_controls([0.1, 0.9, 0.5, 0.7], CC, k=1)] == ["CC-02"]


def test_close_call_when_first_barely_beats_second():
    assert is_close_call([("CC-01", 0.760), ("CC-02", 0.752), ("CC-03", 0.5)])


def test_clear_winner_is_not_a_close_call():
    assert not is_close_call([("CC-01", 0.86), ("CC-02", 0.80), ("CC-03", 0.5)])


def test_public_table_has_no_csa_text():
    rows = [("A.4.4 (e)", [("CC-06", 0.82), ("CC-09", 0.76), ("CC-07", 0.70)])]
    out = table(rows, {"A.4.4 (e)": {"CC-06"}})
    assert "| A.4.4 (e) | CC-06 | CC-06 0.82 | CC-09 0.76 | CC-07 0.70 | 0.060 |  |" in out
    assert "CSA text" not in out


def test_review_table_adds_text_and_escapes_pipes():
    rows = [("A.1.4 (a)", [("CC-07", 0.71), ("CC-05", 0.70), ("CC-01", 0.68)])]
    out = table(rows, {}, {"A.1.4 (a)": "train | staff"})
    assert "CSA text" in out
    assert "train / staff" in out           # a raw | would break the markdown table
    assert "close call" in out


def test_loaders_read_the_real_yaml_files():
    ids, texts = load_controls()
    assert ids[0] == "CC-01" and len(ids) == len(texts) == 9
    mapped = load_mapped()
    assert mapped["A.4.4 (e)"] == {"CC-06"}
