from attest.checks.accounts import check_acc_01, check_acc_02, check_acc_03, check_acc_04, check_acc_05
from attest.snapshot import get_config_values, get_passwd_accounts, get_shadow, get_sudoers_data, load_snapshot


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
    result = check_acc_01(get_passwd_accounts(snapshot))
    assert (result["id"], result["status"]) == ("ACC-01", "error")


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
    result = check_acc_02(get_shadow(snapshot))
    assert (result["id"], result["status"]) == ("ACC-02", "error")


def test_no_shadow_evidence_at_all_is_an_error():
    assert acc_02_status({}) == "error"


def test_weak_sample_fails_acc_02():
    assert acc_02_status(load_snapshot("samples/weak.json")) == "fail"


def test_hardened_sample_passes_acc_02():
    assert acc_02_status(load_snapshot("samples/hardened.json")) == "pass"


# ---------- ACC-03: passwords expire (PASS_MAX_DAYS in /etc/login.defs) ----------

def acc_03_status(snapshot):
    return check_acc_03(get_config_values(snapshot, "/etc/login.defs"))["status"]


def login_defs(content):
    return {"files": {"/etc/login.defs": {"status": "ok", "content": content}}}


def test_password_expiry_within_limit_passes():
    assert acc_03_status(login_defs("PASS_MAX_DAYS 90\n")) == "pass"


def test_password_expiry_exactly_at_limit_passes():
    assert acc_03_status(login_defs("PASS_MAX_DAYS 365\n")) == "pass"


def test_password_expiry_one_day_over_limit_fails():
    assert acc_03_status(login_defs("PASS_MAX_DAYS 366\n")) == "fail"


def test_ubuntu_default_never_expire_fails():
    assert acc_03_status(login_defs("PASS_MAX_DAYS\t99999\n")) == "fail"


def test_commented_out_good_value_does_not_count():
    assert acc_03_status(login_defs("# PASS_MAX_DAYS 90\nPASS_MAX_DAYS 99999\n")) == "fail"


def test_setting_missing_means_default_applies_so_fails():
    assert acc_03_status(login_defs("UMASK 022\n")) == "fail"


def test_non_number_expiry_fails():
    assert acc_03_status(login_defs("PASS_MAX_DAYS abc\n")) == "fail"


def test_login_defs_not_found_fails():
    assert acc_03_status({"files": {"/etc/login.defs": {"status": "not found"}}}) == "fail"


def test_login_defs_unreadable_is_an_error():
    snapshot = {"files": {"/etc/login.defs": {"status": "permission denied"}}}
    result = check_acc_03(get_config_values(snapshot, "/etc/login.defs"))
    assert (result["id"], result["status"]) == ("ACC-03", "error")


def test_weak_sample_fails_acc_03():
    assert acc_03_status(load_snapshot("samples/weak.json")) == "fail"


def test_hardened_sample_passes_acc_03():
    assert acc_03_status(load_snapshot("samples/hardened.json")) == "pass"


# ---------- ACC-04: minimum password length (minlen in pwquality.conf) ----------

PWQUALITY = "/etc/security/pwquality.conf"


def acc_04_status(snapshot):
    return check_acc_04(get_config_values(snapshot, PWQUALITY, sep="="))["status"]


def pwquality(content):
    return {"files": {PWQUALITY: {"status": "ok", "content": content}}}


def test_minlen_at_limit_passes():
    assert acc_04_status(pwquality("minlen = 14\n")) == "pass"


def test_minlen_above_limit_passes():
    assert acc_04_status(pwquality("minlen=20\n")) == "pass"


def test_minlen_one_below_limit_fails():
    assert acc_04_status(pwquality("minlen = 13\n")) == "fail"


def test_commented_out_minlen_does_not_count():
    assert acc_04_status(pwquality("# minlen = 14\nminlen = 6\n")) == "fail"


def test_minlen_missing_fails():
    assert acc_04_status(pwquality("enforce_for_root\n")) == "fail"


def test_non_number_minlen_fails():
    assert acc_04_status(pwquality("minlen = abc\n")) == "fail"


def test_pwquality_not_installed_fails():
    assert acc_04_status({"files": {PWQUALITY: {"status": "not found"}}}) == "fail"


def test_pwquality_unreadable_is_an_error():
    snapshot = {"files": {PWQUALITY: {"status": "permission denied"}}}
    result = check_acc_04(get_config_values(snapshot, PWQUALITY, sep="="))
    assert (result["id"], result["status"]) == ("ACC-04", "error")


def test_weak_sample_fails_acc_04():
    assert acc_04_status(load_snapshot("samples/weak.json")) == "fail"


def test_hardened_sample_passes_acc_04():
    assert acc_04_status(load_snapshot("samples/hardened.json")) == "pass"


# ---------- ACC-05: no passwordless sudo (sudoers + sudoers.d) ----------

MAIN_SUDOERS = "Defaults env_reset\nroot ALL=(ALL:ALL) ALL\n%sudo ALL=(ALL:ALL) ALL\n@includedir /etc/sudoers.d\n"


def sudo_snapshot(main=MAIN_SUDOERS, dropins=None, dir_status="ok"):
    """Main /etc/sudoers plus drop-in files {name: content} listed in /etc/sudoers.d."""
    dropins = dropins or {}
    files = {"/etc/sudoers": {"status": "ok", "content": main}}
    for name, content in dropins.items():
        files["/etc/sudoers.d/" + name] = {"status": "ok", "content": content}
    listing = {"status": dir_status, "entries": list(dropins)} if dir_status == "ok" else {"status": dir_status}
    return {"files": files, "dirs": {"/etc/sudoers.d": listing}}


def acc_05_status(snapshot):
    return check_acc_05(get_sudoers_data(snapshot))["status"]


def test_normal_sudo_rules_pass():
    assert acc_05_status(sudo_snapshot()) == "pass"


def test_nopasswd_in_a_dropin_file_fails():
    snapshot = sudo_snapshot(dropins={"90-deploy": "deploy ALL=(ALL) NOPASSWD: ALL\n"})
    assert acc_05_status(snapshot) == "fail"


def test_nopasswd_in_the_main_file_fails():
    snapshot = sudo_snapshot(main=MAIN_SUDOERS + "alice ALL=(ALL) NOPASSWD: ALL\n")
    assert acc_05_status(snapshot) == "fail"


def test_nopasswd_for_a_single_command_still_fails():
    snapshot = sudo_snapshot(dropins={"backup": "backup ALL=(root) NOPASSWD: /usr/bin/rsync\n"})
    assert acc_05_status(snapshot) == "fail"


def test_nopasswd_only_in_a_comment_passes():
    snapshot = sudo_snapshot(dropins={"README": "# Never use NOPASSWD here.\n"})
    assert acc_05_status(snapshot) == "pass"


def test_no_sudoers_d_folder_judges_the_main_file_alone():
    assert acc_05_status(sudo_snapshot(dir_status="not found")) == "pass"


def test_sudoers_d_not_listable_is_an_error():
    assert acc_05_status(sudo_snapshot(dir_status="permission denied")) == "error"


def test_main_sudoers_unreadable_is_an_error():
    snapshot = sudo_snapshot()
    snapshot["files"]["/etc/sudoers"] = {"status": "permission denied"}
    result = check_acc_05(get_sudoers_data(snapshot))
    assert (result["id"], result["status"]) == ("ACC-05", "error")


def test_listed_dropin_that_could_not_be_read_is_an_error_not_a_pass():
    snapshot = sudo_snapshot(dropins={"90-deploy": "deploy ALL=(ALL) NOPASSWD: ALL\n"})
    snapshot["files"]["/etc/sudoers.d/90-deploy"] = {"status": "permission denied"}
    assert acc_05_status(snapshot) == "error"


def test_listed_dropin_missing_from_files_is_an_error_not_a_pass():
    snapshot = sudo_snapshot(dropins={"90-deploy": "x"})
    del snapshot["files"]["/etc/sudoers.d/90-deploy"]
    assert acc_05_status(snapshot) == "error"


def test_sudoers_data_is_keyed_by_full_linux_paths():
    data = get_sudoers_data(sudo_snapshot(dropins={"90-deploy": "deploy ALL=(ALL) NOPASSWD: ALL\n"}))
    assert list(data) == ["/etc/sudoers", "/etc/sudoers.d/90-deploy"]


def test_weak_sample_fails_acc_05():
    assert acc_05_status(load_snapshot("samples/weak.json")) == "fail"


def test_hardened_sample_passes_acc_05():
    assert acc_05_status(load_snapshot("samples/hardened.json")) == "pass"
