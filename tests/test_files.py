from attest.checks.files import FILE_CHECKS, check_file
from attest.snapshot import get_file_meta, load_snapshot


def find_check(check_id):
    for check in FILE_CHECKS:
        if check["id"] == check_id:
            return check
    raise ValueError(f"No check with id {check_id!r} in FILE_CHECKS")


def file_status(check_id, snapshot):
    check = find_check(check_id)
    return check_file(get_file_meta(snapshot, check["path"]), check)["status"]


def shadow(mode, owner="root"):
    return {"files": {"/etc/shadow": {"status": "meta only", "mode": mode, "owner": owner}}}


def passwd(mode, owner="root", status="ok"):
    return {"files": {"/etc/passwd": {"status": status, "content": "root:x:0:0::/root:/bin/bash\n", "mode": mode, "owner": owner}}}


# ---------- FILE-01: /etc/shadow no looser than 0640, owned by root ----------

def test_shadow_at_the_limit_passes():
    assert file_status("FILE-01", shadow("0640")) == "pass"


def test_shadow_stricter_than_the_limit_passes():
    assert file_status("FILE-01", shadow("0600")) == "pass"
    assert file_status("FILE-01", shadow("0000")) == "pass"


def test_shadow_readable_by_everyone_fails():
    assert file_status("FILE-01", shadow("0644")) == "fail"


def test_shadow_0604_fails_even_though_604_is_less_than_640():
    # others can read the password hashes: bits matter, not the size of the number
    assert file_status("FILE-01", shadow("0604")) == "fail"


def test_shadow_writable_by_group_fails():
    assert file_status("FILE-01", shadow("0660")) == "fail"


def test_shadow_with_setuid_bit_fails():
    assert file_status("FILE-01", shadow("4640")) == "fail"


def test_shadow_owned_by_a_normal_user_fails():
    assert file_status("FILE-01", shadow("0640", owner="alice")) == "fail"


# ---------- FILE-02: /etc/passwd no looser than 0644, owned by root ----------

def test_passwd_at_the_limit_passes():
    assert file_status("FILE-02", passwd("0644")) == "pass"


def test_passwd_read_only_for_everyone_passes():
    assert file_status("FILE-02", passwd("0444")) == "pass"


def test_passwd_writable_by_others_fails():
    assert file_status("FILE-02", passwd("0646")) == "fail"


def test_passwd_writable_by_everyone_fails():
    assert file_status("FILE-02", passwd("0666")) == "fail"


def test_passwd_owned_by_a_normal_user_fails():
    assert file_status("FILE-02", passwd("0644", owner="alice")) == "fail"


def test_metadata_is_used_even_when_content_was_unreadable():
    assert file_status("FILE-02", passwd("0644", status="permission denied")) == "pass"


# ---------- Broken or missing evidence ----------

def test_file_not_found_is_an_error():
    snapshot = {"files": {"/etc/passwd": {"status": "not found"}}}
    assert file_status("FILE-02", snapshot) == "error"


def test_file_never_collected_is_an_error():
    assert file_status("FILE-02", {}) == "error"


def test_mode_that_is_not_octal_is_an_error():
    assert file_status("FILE-02", passwd("0999")) == "error"


def test_garbage_mode_is_an_error():
    assert file_status("FILE-02", passwd("0x9z")) == "error"


def test_missing_mode_value_is_an_error():
    assert file_status("FILE-02", passwd(None)) == "error"


def test_result_has_the_check_id():
    check = find_check("FILE-01")
    result = check_file(get_file_meta(shadow("0640"), "/etc/shadow"), check)
    assert (result["id"], result["status"]) == ("FILE-01", "pass")


# ---------- The sample files ----------

def test_weak_sample_fails_both_file_checks():
    snapshot = load_snapshot("samples/weak.json")
    assert file_status("FILE-01", snapshot) == "fail"
    assert file_status("FILE-02", snapshot) == "fail"


def test_hardened_sample_passes_both_file_checks():
    snapshot = load_snapshot("samples/hardened.json")
    assert file_status("FILE-01", snapshot) == "pass"
    assert file_status("FILE-02", snapshot) == "pass"
