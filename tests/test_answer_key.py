"""The real CIS spreadsheet is git-ignored (licence), so these tests build a tiny workbook with the same layout."""
import openpyxl
import pytest

from attest.crosswalk.answer_key import load_answer_key

SHEET = "All CIS Controls & Safeguards"


def make_workbook(tmp_path, rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = SHEET
    ws.append([None, "CIS Control", "CIS Safeguard"] + [None] * 8 + ["CSF Subcategories"])  # header row
    for safeguard, subcategory in rows:
        row = [None] * 13
        row[2], row[11] = safeguard, subcategory
        ws.append(row)
    path = tmp_path / "key.xlsx"
    wb.save(path)
    return path


def test_groups_subcategories_per_safeguard(tmp_path):
    path = make_workbook(tmp_path, [(1.1, "ID.AM-01"), (1.1, "ID.AM-08"), (1.2, "PR.PS-03")])
    assert load_answer_key(path) == {"1.1": {"ID.AM-01", "ID.AM-08"}, "1.2": {"PR.PS-03"}}


def test_number_and_text_ids_become_the_same_type(tmp_path):
    # Excel stores 1.1 as a number but "3.10" as text (as a number it would be 3.1)
    path = make_workbook(tmp_path, [(1.1, "ID.AM-01"), ("3.10", "PR.DS-02")])
    key = load_answer_key(path)
    assert set(key) == {"1.1", "3.10"}
    assert all(isinstance(k, str) for k in key)


@pytest.mark.parametrize("rows", [
    [(1.1, None)],          # safeguard with no mapping
    [(None, "ID.AM-01")],   # control heading row, no safeguard
])
def test_rows_without_a_pair_are_skipped(tmp_path, rows):
    assert load_answer_key(make_workbook(tmp_path, rows)) == {}


def test_duplicate_pair_counts_once(tmp_path):
    path = make_workbook(tmp_path, [(1.1, "ID.AM-01"), (1.1, "ID.AM-01")])
    assert load_answer_key(path) == {"1.1": {"ID.AM-01"}}
