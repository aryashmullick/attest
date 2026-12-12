"""The real NIST export is git-ignored, so these tests use small hand-made files with the same layout."""
import json

from attest.crosswalk.sources import load_subcategories


def write_export(tmp_path, elements):
    path = tmp_path / "csf.json"
    path.write_text(json.dumps({"response": {"elements": {"elements": elements}}}), encoding="utf-8")
    return path


def sub(sub_id, text=None):
    e = {"element_identifier": sub_id, "element_type": "subcategory", "title": ""}
    if text is not None:
        e["text"] = text
    return e


def withdrawn(sub_id):
    return {"element_identifier": "WR-" + sub_id, "element_type": "withdraw_reason", "text": "Incorporated into X"}


def test_keeps_active_subcategories_with_their_text(tmp_path):
    path = write_export(tmp_path, [sub("PR.AA-01", "Identities are managed"), sub("DE.CM-01", "Networks are monitored")])
    assert load_subcategories(path) == {"PR.AA-01": "Identities are managed", "DE.CM-01": "Networks are monitored"}


def test_duplicate_entries_without_text_are_ignored(tmp_path):
    path = write_export(tmp_path, [sub("GV.OC-01"), sub("GV.OC-01", "Mission is understood"), sub("GV.OC-01")])
    assert load_subcategories(path) == {"GV.OC-01": "Mission is understood"}


def test_withdrawn_removed_whether_reason_comes_before_or_after(tmp_path):
    path = write_export(tmp_path, [
        withdrawn("ID.AM-06"), sub("ID.AM-06", "old"),      # reason first
        sub("ID.BE-01", "old"), withdrawn("ID.BE-01"),      # reason after
        sub("PR.AA-01", "current"),
    ])
    assert load_subcategories(path) == {"PR.AA-01": "current"}


def test_withdrawn_ids_starting_with_r_are_not_mangled(tmp_path):
    # regression: .strip("WR-") turned "WR-RS.AN-01" into "S.AN-01", so RS./RC. stayed in
    path = write_export(tmp_path, [sub("RS.AN-01", "old"), withdrawn("RS.AN-01"),
                                   sub("RC.RP-02", "old"), withdrawn("RC.RP-02")])
    assert load_subcategories(path) == {}


def test_other_element_types_are_skipped(tmp_path):
    path = write_export(tmp_path, [
        {"element_identifier": "GV", "element_type": "function", "text": "GOVERN"},
        {"element_identifier": "GV.OC", "element_type": "category", "text": "Context"},
        sub("GV.OC-01", "Mission is understood"),
    ])
    assert list(load_subcategories(path)) == ["GV.OC-01"]


def test_reads_utf8_curly_apostrophes(tmp_path):
    path = write_export(tmp_path, [sub("GV.OC-02", "The organization’s role")])
    assert load_subcategories(path)["GV.OC-02"] == "The organization’s role"


# ---------- load_safeguards (CIS sheet, same layout as the answer key) ----------
import openpyxl  # noqa: E402

from attest.crosswalk.sources import load_safeguards  # noqa: E402


def write_sheet(tmp_path, rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "All CIS Controls & Safeguards"
    ws.append(["header"])
    for safeguard, title, desc, subcategory in rows:
        row = [None] * 13
        row[2], row[5], row[6], row[11] = safeguard, title, desc, subcategory
        ws.append(row)
    path = tmp_path / "cis.xlsx"
    wb.save(path)
    return path


def test_safeguard_text_is_title_plus_description_once(tmp_path):
    path = write_sheet(tmp_path, [
        (1.1, "Inventory", "Keep a list of assets", "ID.AM-01"),
        (1.1, "Inventory", "Keep a list of assets", "ID.AM-08"),   # same safeguard, second row
        ("3.10", "Encrypt", "Encrypt data in transit", "PR.DS-02"),
    ])
    assert load_safeguards(path, {"1.1", "3.10"}) == {
        "1.1": "Inventory Keep a list of assets",
        "3.10": "Encrypt Encrypt data in transit",
    }


def test_only_wanted_safeguards_are_kept(tmp_path):
    path = write_sheet(tmp_path, [(1.1, "A", "a", "ID.AM-01"), (1.2, "B", "b", None)])
    assert list(load_safeguards(path, {"1.1"})) == ["1.1"]
