from attest.checks.ssh import SSH_CHECKS, check_setting_equals, check_ssh_04
from attest.snapshot import get_sshd_settings, load_snapshot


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
    snapshot = {"sshd_settings": "permitrootlogin no\nmaxauthtries 4\n"}
    settings = get_sshd_settings(snapshot)
    assert settings == {"permitrootlogin": "no", "maxauthtries": "4"}


def test_last_line_without_newline_is_still_read():
    snapshot = {"sshd_settings": "permitrootlogin no\nmaxauthtries 4"}
    settings = get_sshd_settings(snapshot)
    assert settings["maxauthtries"] == "4"


def test_blank_lines_are_ignored():
    snapshot = {"sshd_settings": "\n\npermitrootlogin no\n\n"}
    settings = get_sshd_settings(snapshot)
    assert settings == {"permitrootlogin": "no"}


def test_name_without_value_is_skipped():
    snapshot = {"sshd_settings": "maxauthtries\npermitrootlogin no\n"}
    settings = get_sshd_settings(snapshot)
    assert "maxauthtries" not in settings
    assert settings["permitrootlogin"] == "no"


def test_value_with_spaces_is_kept_whole():
    snapshot = {"sshd_settings": "authorizedkeysfile .ssh/authorized_keys .ssh/authorized_keys2\n"}
    settings = get_sshd_settings(snapshot)
    assert settings["authorizedkeysfile"] == ".ssh/authorized_keys .ssh/authorized_keys2"


def test_empty_text_gives_no_settings():
    snapshot = {"sshd_settings": ""}
    assert get_sshd_settings(snapshot) == {}


# ---------- When the SSH evidence is missing ----------

def test_snapshot_without_ssh_evidence_gives_no_settings():
    snapshot = {}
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
