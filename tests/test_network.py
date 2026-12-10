from attest.checks.network import SYSCTL_COMMAND, check_net_03
from attest.snapshot import get_command_values, load_snapshot


def get_sysctl(snapshot):
    return get_command_values(snapshot, SYSCTL_COMMAND, "=")


def snapshot_with_sysctl(stdout, returncode=0, status="ok"):
    entry = {"status": status, "returncode": returncode, "stdout": stdout, "stderr": ""}
    return {"commands": {SYSCTL_COMMAND: entry}}


def net_03_status(snapshot):
    return check_net_03(get_sysctl(snapshot))["status"]


SAFE = "net.ipv4.tcp_syncookies = 1\nnet.ipv4.ip_forward = 0\n"


# ---------- get_command_values (on sysctl output) ----------

def test_get_sysctl_parses_key_equals_value():
    assert get_sysctl(snapshot_with_sysctl(SAFE)) == {
        "net.ipv4.tcp_syncookies": "1",
        "net.ipv4.ip_forward": "0",
    }


def test_get_sysctl_gives_none_on_nonzero_exit():
    # sysctl exits nonzero if a key doesn't exist: the output can't be trusted
    assert get_sysctl(snapshot_with_sysctl(SAFE, returncode=255)) is None


def test_get_sysctl_gives_none_when_not_installed():
    assert get_sysctl(snapshot_with_sysctl("", status="not installed")) is None


def test_get_sysctl_gives_none_when_never_collected():
    assert get_sysctl({}) is None


# ---------- NET-03: kernel network hardening ----------

def test_syncookies_on_and_forwarding_off_passes():
    assert net_03_status(snapshot_with_sysctl(SAFE)) == "pass"


def test_syncookies_off_fails():
    stdout = "net.ipv4.tcp_syncookies = 0\nnet.ipv4.ip_forward = 0\n"
    assert net_03_status(snapshot_with_sysctl(stdout)) == "fail"


def test_ip_forwarding_on_fails():
    # this is what a default WSL machine looks like
    stdout = "net.ipv4.tcp_syncookies = 1\nnet.ipv4.ip_forward = 1\n"
    assert net_03_status(snapshot_with_sysctl(stdout)) == "fail"


def test_one_setting_missing_fails():
    assert net_03_status(snapshot_with_sysctl("net.ipv4.tcp_syncookies = 1\n")) == "fail"


def test_unexpected_value_fails():
    # deny-by-default: only exactly "1" and "0" pass
    stdout = "net.ipv4.tcp_syncookies = 2\nnet.ipv4.ip_forward = 0\n"
    assert net_03_status(snapshot_with_sysctl(stdout)) == "fail"


def test_nonzero_exit_is_an_error():
    assert net_03_status(snapshot_with_sysctl(SAFE, returncode=255)) == "error"


def test_empty_output_is_an_error():
    assert net_03_status(snapshot_with_sysctl("")) == "error"


def test_command_never_collected_is_an_error():
    assert check_net_03(get_sysctl({})) == {"id": "NET-03", "status": "error"}


# ---------- The sample files ----------

def test_weak_sample_fails_net_03():
    assert net_03_status(load_snapshot("samples/weak.json")) == "fail"


def test_hardened_sample_passes_net_03():
    assert net_03_status(load_snapshot("samples/hardened.json")) == "pass"
