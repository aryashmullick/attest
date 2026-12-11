from attest.checks.logging import check_log_02
from attest.snapshot import get_command, load_snapshot

FAIL2BAN = "systemctl is-active fail2ban"


def snapshot_with_command(entry):
    return {"commands": {FAIL2BAN: entry}}


def log_02_status(snapshot):
    return check_log_02(get_command(snapshot, FAIL2BAN))["status"]


# ---------- get_command ----------

def test_get_command_returns_the_entry_when_it_ran():
    entry = {"status": "ok", "returncode": 0, "stdout": "active\n", "stderr": ""}
    assert get_command(snapshot_with_command(entry), FAIL2BAN) == entry


def test_get_command_gives_none_when_the_tool_was_not_installed():
    assert get_command(snapshot_with_command({"status": "not installed"}), FAIL2BAN) is None


def test_get_command_gives_none_when_never_collected():
    assert get_command({}, FAIL2BAN) is None


# ---------- LOG-02: fail2ban running ----------

def test_fail2ban_active_passes():
    entry = {"status": "ok", "returncode": 0, "stdout": "active\n", "stderr": ""}
    assert log_02_status(snapshot_with_command(entry)) == "pass"


def test_fail2ban_inactive_fails():
    entry = {"status": "ok", "returncode": 3, "stdout": "inactive\n", "stderr": ""}
    assert log_02_status(snapshot_with_command(entry)) == "fail"


def test_fail2ban_not_installed_fails():
    # exit code 4 = systemd has no such service: we looked, and there is no protection
    entry = {"status": "ok", "returncode": 4, "stdout": "inactive\n", "stderr": ""}
    assert log_02_status(snapshot_with_command(entry)) == "fail"


def test_systemctl_itself_missing_is_an_error():
    # FileNotFoundError was about systemctl, so we couldn't ask at all
    assert log_02_status(snapshot_with_command({"status": "not installed"})) == "error"


def test_command_never_collected_is_an_error():
    result = check_log_02(get_command({}, FAIL2BAN))
    assert (result["id"], result["status"]) == ("LOG-02", "error")


def test_missing_returncode_fails_safe():
    assert log_02_status(snapshot_with_command({"status": "ok", "stdout": ""})) == "fail"


# ---------- The sample files ----------

def test_weak_sample_fails_log_02():
    assert log_02_status(load_snapshot("samples/weak.json")) == "fail"


def test_hardened_sample_passes_log_02():
    assert log_02_status(load_snapshot("samples/hardened.json")) == "pass"
