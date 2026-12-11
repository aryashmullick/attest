import pytest

from attest.checks.ssh import SSH_CHECKS, check_setting_equals, check_ssh_04


def find_check(check_id: str) -> dict:
    for check in SSH_CHECKS:
        if check["id"] == check_id:
            return check
    raise ValueError(f"No check with id {check_id!r} in SSH_CHECKS")

SETTING_EQUALS_CASES = [
    ("SSH-01", {"permitrootlogin": "no"}, "pass"),
    ("SSH-01", {"permitrootlogin": "yes"}, "fail"),
    ("SSH-01", {"permitrootlogin": "prohibit-password"}, "fail"),  # Ubuntu default: root can still log in with a key
    ("SSH-01", {}, "error"),
    ("SSH-02", {"passwordauthentication": "no"}, "pass"),
    ("SSH-02", {"passwordauthentication": "yes"}, "fail"),
    ("SSH-02", {}, "error"),
    ("SSH-03", {"permitemptypasswords": "no"}, "pass"),
    ("SSH-03", {"permitemptypasswords": "yes"}, "fail"),
    ("SSH-03", {}, "error"),
]


@pytest.mark.parametrize("check_id, ssh_data, expected", SETTING_EQUALS_CASES)
def test_setting_equals(check_id, ssh_data, expected):
    result = check_setting_equals(ssh_data=ssh_data, check=find_check(check_id))
    assert (result["id"], result["status"]) == (check_id, expected)


MAXAUTHTRIES_CASES = [
    ("3", "pass"),
    ("4", "pass"),
    ("5", "fail"),
    ("6", "fail"),
    ("abc", "error"),
    (None, "error"),
]


@pytest.mark.parametrize("value, expected", MAXAUTHTRIES_CASES)
def test_ssh_04_maxauthtries(value, expected):
    ssh_data = {} if value is None else {"maxauthtries": value}
    result = check_ssh_04(ssh_data=ssh_data)
    assert (result["id"], result["status"]) == ("SSH-04", expected)


def test_unknown_check_id_is_a_clear_error():
    with pytest.raises(ValueError, match="SH-01"):
        find_check("SH-01")
