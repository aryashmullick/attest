"""The real CSA workbook is git-ignored, so these tests build a small one with the same layout."""
import openpyxl

from attest.crosswalk.csa_source import load_csa


def write_sheet(tmp_path, rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Self-Assessment"
    for row in rows:
        ws.append(row)
    path = tmp_path / "ce.xlsx"
    wb.save(path)
    return path


HEADER = ["Clause", "Classical Cybersecurity", "Cloud Security", "OT Security", "AI Security"]


def test_reads_clause_and_classical_text(tmp_path):
    path = write_sheet(tmp_path, [HEADER, ["A.1.4 (a)", "Train staff", "#", "OT text", "#"]])
    assert load_csa(path) == {"A.1.4 (a)": "Train staff"}


def test_skips_title_header_section_and_blank_rows(tmp_path):
    path = write_sheet(tmp_path, [
        ["2.  Cyber Essentials mark questionnaire"],
        [],
        HEADER,
        ["A.1 Assets: People – Equip employees"],          # section heading, not a clause
        ["A.1.4 (a)", "Train staff", "#", "#", "#"],
    ])
    assert list(load_csa(path)) == ["A.1.4 (a)"]


def test_rejects_ids_that_only_start_like_a_clause(tmp_path):
    path = write_sheet(tmp_path, [
        HEADER,
        ["A.1.4 (a) extra", "x"],
        ["A.1.4 (ab)", "x"],
        ["A.1.4", "x"],
        ["A.10.4 (b)", "Two-digit section is fine"],
    ])
    assert load_csa(path) == {"A.10.4 (b)": "Two-digit section is fine"}


def test_line_breaks_in_cells_become_spaces(tmp_path):
    path = write_sheet(tmp_path, [HEADER, ["A.5.4 (l)", "Use long\npassphrases", "#", "#", "#"]])
    assert load_csa(path)["A.5.4 (l)"] == "Use long passphrases"


def test_only_classical_column_is_used(tmp_path):
    path = write_sheet(tmp_path, [HEADER, ["A.2.4 (a)", "Keep an inventory", "cloud extra", "OT extra", "AI extra"]])
    assert load_csa(path)["A.2.4 (a)"] == "Keep an inventory"
