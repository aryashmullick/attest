from attest.checks.accounts import check_acc_01, check_acc_02
from attest.snapshot import get_passwd_accounts, get_shadow, load_snapshot


def snapshot_with_passwd(content):
    return {"files": {"/etc/passwd": {"status": "ok", "content": content, "mode": "0644", "owner": "root"}}}


def acc_01_status(snapshot):
    return check_acc_01(get_passwd_accounts(snapshot))["status"]


ROOT = "root:x:0:0:root:/root:/bin/bash\n"
ALICE = "alice:x:1000:1000:Alice:/home/alice:/bin/bash\n"


# ---------- Reading /etc/passwd ----------

def test_reads_name_and_uid_from_each_line():
    accounts = get_passwd_accounts(snapshot_with_passwd(ROOT + ALICE))
    assert accounts == [{"name": "root", "uid": "0"}, {"name": "alice", "uid": "1000"}]


def test_line_too_short_to_have_a_uid_is_skipped():
    accounts = get_passwd_accounts(snapshot_with_passwd(ROOT + "broken:x\n"))
    assert accounts == [{"name": "root", "uid": "0"}]


def test_unreadable_passwd_gives_none_not_an_empty_list():
    snapshot = {"files": {"/etc/passwd": {"status": "permission denied"}}}
    assert get_passwd_accounts(snapshot) is None


def test_missing_passwd_gives_none():
    assert get_passwd_accounts({}) is None


# ---------- ACC-01: only root has UID 0 ----------

def test_only_root_with_uid_0_passes():
    assert acc_01_status(snapshot_with_passwd(ROOT + ALICE)) == "pass"


def test_second_uid_0_account_fails():
    backdoor = "toor:x:0:0:backdoor:/root:/bin/bash\n"
    assert acc_01_status(snapshot_with_passwd(ROOT + backdoor + ALICE)) == "fail"


def test_renamed_root_fails():
    renamed = "admin:x:0:0:root:/root:/bin/bash\n"
    assert acc_01_status(snapshot_with_passwd(renamed + ALICE)) == "fail"


def test_root_with_a_different_uid_fails():
    odd_root = "root:x:1000:0:root:/root:/bin/bash\n"
    assert acc_01_status(snapshot_with_passwd(odd_root)) == "fail"


def test_no_root_at_all_fails():
    assert acc_01_status(snapshot_with_passwd(ALICE)) == "fail"


def test_empty_passwd_fails():
    assert acc_01_status(snapshot_with_passwd("")) == "fail"


def test_unreadable_passwd_is_an_error():
    snapshot = {"files": {"/etc/passwd": {"status": "permission denied"}}}
    assert check_acc_01(get_passwd_accounts(snapshot)) == {"id": "ACC-01", "status": "error"}


# ---------- The sample files ----------

def test_weak_sample_fails_acc_01():
    assert acc_01_status(load_snapshot("samples/weak.json")) == "fail"


def test_hardened_sample_passes_acc_01():
    assert acc_01_status(load_snapshot("samples/hardened.json")) == "pass"


# ---------- ACC-02: no account with an empty password ----------

def snapshot_with_shadow(accounts):
    """Build a minimal snapshot where /etc/shadow was read and redacted to `accounts`."""
    return {"shadow": {"status": "ok", "accounts": accounts}}


def acc_02_status(snapshot):
    return check_acc_02(get_shadow(snapshot))["status"]


def test_all_passwords_set_or_locked_passes():
    snapshot = snapshot_with_shadow({"root": "locked", "daemon": "locked", "alice": "set"})
    assert acc_02_status(snapshot) == "pass"


def test_one_empty_password_fails():
    snapshot = snapshot_with_shadow({"root": "locked", "alice": "set", "bob": "empty"})
    assert acc_02_status(snapshot) == "fail"


def test_empty_root_password_fails():
    snapshot = snapshot_with_shadow({"root": "empty", "alice": "set"})
    assert acc_02_status(snapshot) == "fail"


def test_shadow_with_no_accounts_fails_instead_of_passing_on_nothing():
    assert acc_02_status(snapshot_with_shadow({})) == "fail"


def test_shadow_not_readable_without_sudo_is_an_error():
    snapshot = {"shadow": {"status": "permission denied"}}
    assert check_acc_02(get_shadow(snapshot)) == {"id": "ACC-02", "status": "error"}


def test_no_shadow_evidence_at_all_is_an_error():
    assert acc_02_status({}) == "error"


def test_weak_sample_fails_acc_02():
    assert acc_02_status(load_snapshot("samples/weak.json")) == "fail"


def test_hardened_sample_passes_acc_02():
    assert acc_02_status(load_snapshot("samples/hardened.json")) == "pass"
