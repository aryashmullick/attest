from attest.checks.ssh import SSH_CHECKS, check_setting_equals, check_ssh_04
from attest.snapshot import get_config_values, get_sshd_settings, load_snapshot


def snapshot_with_sshd_output(text):
    """Build a minimal snapshot where `sshd -T` ran and printed `text`."""
    return {"commands": {"sshd -T": {"status": "ok", "returncode": 0, "stdout": text, "stderr": ""}}}


def run_all_ssh_checks(settings):
    """Run SSH-01..04 on some settings and return {check id: status}."""
    statuses = {}
    for check in SSH_CHECKS:
        result = check_setting_equals(ssh_data=settings, check=check)
        statuses[result["id"]] = result["status"]
    result = check_ssh_04(settings)
    statuses[result["id"]] = result["status"]
    return statuses



def test_reads_each_line_as_name_and_value():
    snapshot = snapshot_with_sshd_output("permitrootlogin no\nmaxauthtries 4\n")
    settings = get_sshd_settings(snapshot)
    assert settings == {"permitrootlogin": "no", "maxauthtries": "4"}


def test_last_line_without_newline_is_still_read():
    snapshot = snapshot_with_sshd_output("permitrootlogin no\nmaxauthtries 4")
    settings = get_sshd_settings(snapshot)
    assert settings["maxauthtries"] == "4"


def test_blank_lines_are_ignored():
    snapshot = snapshot_with_sshd_output("\n\npermitrootlogin no\n\n")
    settings = get_sshd_settings(snapshot)
    assert settings == {"permitrootlogin": "no"}


def test_name_without_value_is_skipped():
    snapshot = snapshot_with_sshd_output("maxauthtries\npermitrootlogin no\n")
    settings = get_sshd_settings(snapshot)
    assert "maxauthtries" not in settings
    assert settings["permitrootlogin"] == "no"


def test_value_with_spaces_is_kept_whole():
    snapshot = snapshot_with_sshd_output("authorizedkeysfile .ssh/authorized_keys .ssh/authorized_keys2\n")
    settings = get_sshd_settings(snapshot)
    assert settings["authorizedkeysfile"] == ".ssh/authorized_keys .ssh/authorized_keys2"


def test_empty_text_gives_no_settings():
    snapshot = snapshot_with_sshd_output("")
    assert get_sshd_settings(snapshot) == {}


# ---------- When the SSH evidence is missing ----------

def test_snapshot_without_ssh_evidence_gives_no_settings():
    snapshot = {}
    assert get_sshd_settings(snapshot) == {}


def test_sshd_not_installed_gives_no_settings():
    snapshot = {"commands": {"sshd -T": {"status": "not installed"}}}
    assert get_sshd_settings(snapshot) == {}


def test_sshd_nonzero_exit_gives_no_settings_even_if_it_printed_something():
    snapshot = {"commands": {"sshd -T": {"status": "ok", "returncode": 255, "stdout": "permitrootlogin no\n", "stderr": "Privilege separation directory does not exist"}}}
    assert get_sshd_settings(snapshot) == {}


def test_without_ssh_evidence_every_check_says_error():
    settings = get_sshd_settings({})
    statuses = run_all_ssh_checks(settings)
    assert statuses == {"SSH-01": "error", "SSH-02": "error", "SSH-03": "error", "SSH-04": "error"}


# ---------- The sample files, start to finish ----------

def test_weak_sample_fails_every_ssh_check():
    snapshot = load_snapshot("samples/weak.json")
    statuses = run_all_ssh_checks(get_sshd_settings(snapshot))
    assert statuses == {"SSH-01": "fail", "SSH-02": "fail", "SSH-03": "fail", "SSH-04": "fail"}


def test_hardened_sample_passes_every_ssh_check():
    snapshot = load_snapshot("samples/hardened.json")
    statuses = run_all_ssh_checks(get_sshd_settings(snapshot))
    assert statuses == {"SSH-01": "pass", "SSH-02": "pass", "SSH-03": "pass", "SSH-04": "pass"}


# ---------- Config files (login.defs style and key = value style) ----------

def snapshot_with_file(path, content):
    return {"files": {path: {"status": "ok", "content": content, "mode": "0644", "owner": "root"}}}


def test_whitespace_style_reads_key_and_value():
    snapshot = snapshot_with_file("/etc/login.defs", "PASS_MAX_DAYS\t90\nUMASK 022\n")
    assert get_config_values(snapshot, "/etc/login.defs") == {"PASS_MAX_DAYS": "90", "UMASK": "022"}


def test_comments_are_ignored_even_when_indented():
    snapshot = snapshot_with_file("/etc/login.defs", "# PASS_MAX_DAYS 90\n   # PASS_MAX_DAYS 30\nPASS_MAX_DAYS 99999\n")
    assert get_config_values(snapshot, "/etc/login.defs") == {"PASS_MAX_DAYS": "99999"}


def test_whitespace_style_keeps_a_value_that_contains_equals():
    snapshot = snapshot_with_file("/etc/login.defs", "ENV_PATH\tPATH=/usr/local/bin:/usr/bin\n")
    assert get_config_values(snapshot, "/etc/login.defs") == {"ENV_PATH": "PATH=/usr/local/bin:/usr/bin"}


def test_equals_style_strips_spaces_around_key_and_value():
    snapshot = snapshot_with_file("/etc/security/pwquality.conf", "minlen = 14\n")
    assert get_config_values(snapshot, "/etc/security/pwquality.conf", sep="=") == {"minlen": "14"}


def test_equals_style_without_spaces():
    snapshot = snapshot_with_file("/etc/security/pwquality.conf", "minlen=14\n")
    assert get_config_values(snapshot, "/etc/security/pwquality.conf", sep="=") == {"minlen": "14"}


def test_equals_style_splits_only_on_the_first_equals():
    snapshot = snapshot_with_file("/etc/security/pwquality.conf", "badwords = a=b\n")
    assert get_config_values(snapshot, "/etc/security/pwquality.conf", sep="=") == {"badwords": "a=b"}


def test_equals_style_skips_lines_without_equals():
    snapshot = snapshot_with_file("/etc/security/pwquality.conf", "enforce_for_root\nminlen = 14\n")
    assert get_config_values(snapshot, "/etc/security/pwquality.conf", sep="=") == {"minlen": "14"}


def test_config_file_not_found_gives_empty_settings():
    snapshot = {"files": {"/etc/security/pwquality.conf": {"status": "not found"}}}
    assert get_config_values(snapshot, "/etc/security/pwquality.conf", sep="=") == {}


def test_config_file_unreadable_gives_none():
    snapshot = {"files": {"/etc/login.defs": {"status": "permission denied"}}}
    assert get_config_values(snapshot, "/etc/login.defs") is None


def test_config_file_never_collected_gives_none():
    assert get_config_values({}, "/etc/login.defs") is None
