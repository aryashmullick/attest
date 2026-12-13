"""Log parser: prefix split and message patterns, on hand-written lines shaped like real sshd logs."""
import pytest

from attest.logs.parse import parse_event, parse_file, parse_line, parse_message

PREFIX = "Dec 10 06:55:46 LabSZ sshd[24200]: "


def event(message):
    return parse_message(parse_line(PREFIX + message)["message"])


# ---------- prefix ----------

def test_prefix_fields():
    p = parse_line(PREFIX + "Invalid user bob from 1.2.3.4")
    assert p == {"month": "Dec", "day": "10", "time": "06:55:46", "host": "LabSZ",
                 "pid": "24200", "message": "Invalid user bob from 1.2.3.4"}


def test_padded_single_digit_day():
    # real auth.log pads days 1-9 with a second space
    assert parse_line("Dec  9 06:55:46 LabSZ sshd[1]: hi")["day"] == "9"


@pytest.mark.parametrize("line", ["garbage", "", "Dec 10 06:55:46 LabSZ cron[1]: not sshd", "Dec x 06:55:46 h sshd[1]: hi"])
def test_lines_without_an_sshd_prefix_are_unparsed(line):
    assert parse_message(parse_line(line)["message"]) == {"type": "unparsed", "count": 1}


# ---------- message types ----------

@pytest.mark.parametrize("message, expected", [
    ("Failed password for root from 1.2.3.4 port 22 ssh2",
     {"type": "failed_password", "user": "root", "ip": "1.2.3.4", "count": 1}),
    ("Failed password for invalid user bob from 1.2.3.4 port 22 ssh2",
     {"type": "failed_password", "user": "bob", "ip": "1.2.3.4", "count": 1}),
    ("Invalid user bob from 1.2.3.4",
     {"type": "invalid_user", "user": "bob", "ip": "1.2.3.4", "count": 1}),
    ("Accepted password for alice from 1.2.3.4 port 22 ssh2",
     {"type": "accepted", "method": "password", "user": "alice", "ip": "1.2.3.4", "count": 1}),
    ("Accepted publickey for alice from 1.2.3.4 port 22 ssh2",
     {"type": "accepted", "method": "publickey", "user": "alice", "ip": "1.2.3.4", "count": 1}),
    ("reverse mapping checking getaddrinfo for x.example.com [1.2.3.4] failed - POSSIBLE BREAK-IN ATTEMPT!",
     {"type": "break_in_attempt", "ip": "1.2.3.4", "count": 1}),
    ("Received disconnect from 1.2.3.4: 11: Bye Bye [preauth]",
     {"type": "disconnect", "ip": "1.2.3.4", "count": 1}),
])
def test_message_types_and_fields(message, expected):
    e = event(message)
    for key, value in expected.items():
        assert e[key] == value


def test_invalid_user_flag_is_a_bool():
    assert event("Failed password for invalid user bob from 1.2.3.4 port 22 ssh2")["invalid_user"] is True
    assert event("Failed password for root from 1.2.3.4 port 22 ssh2")["invalid_user"] is False
    assert event("message repeated 5 times: [ Failed password for invalid user bob from 1.2.3.4 port 22]")["invalid_user"] is True
    assert "invalid" not in event("Failed password for root from 1.2.3.4 port 22 ssh2")


def test_username_with_leading_space():
    # seen in Loghub line 189: an attacker tried the username " 0101"
    assert event("Failed password for invalid user  0101 from 5.188.10.180 port 36279 ssh2")["user"] == "0101"
    assert event("Invalid user  0101 from 5.188.10.180")["user"] == "0101"


def test_disconnect_ip_has_no_trailing_colon():
    # grouping is by IP: "1.2.3.4:" and "1.2.3.4" would look like two attackers
    assert event("Received disconnect from 1.2.3.4: 11: Bye Bye [preauth]")["ip"] == "1.2.3.4"


def test_repeated_failures_keep_their_count():
    e = event("message repeated 5 times: [ Failed password for root from 1.2.3.4 port 22]")
    assert e["type"] == "failed_password"
    assert e["count"] == 5 and isinstance(e["count"], int)
    assert e["ip"] == "1.2.3.4" and e["user"] == "root"


@pytest.mark.parametrize("message", [
    "pam_unix(sshd:auth): check pass; user unknown",
    "Connection closed by 1.2.3.4 [preauth]",
    "Failed none for invalid user bob from 1.2.3.4 port 22 ssh2",
])
def test_unrecognised_messages_are_other(message):
    assert event(message) == {"type": "other", "count": 1}


def test_every_event_has_type_and_count():
    for m in ["Invalid user bob from 1.2.3.4", "something else entirely"]:
        e = event(m)
        assert "type" in e and "count" in e


# ---------- parse_event / parse_file ----------

def test_parse_event_merges_prefix_and_message_fields():
    e = parse_event("Dec 10 06:55:48 LabSZ sshd[24200]: Failed password for root from 1.2.3.4 port 22 ssh2")
    assert e["time"] == "06:55:48" and e["pid"] == "24200"
    assert e["type"] == "failed_password" and e["ip"] == "1.2.3.4" and e["count"] == 1


def test_parse_event_on_garbage():
    assert parse_event("garbage") == {"type": "unparsed", "count": 1}


def test_parse_file_keeps_one_event_per_line(tmp_path):
    log = tmp_path / "auth.log"
    log.write_text(
        "Dec 10 06:55:46 LabSZ sshd[1]: Invalid user bob from 1.2.3.4\n"
        "garbage\n"
        "Dec 10 06:55:47 LabSZ sshd[1]: something else\n", encoding="utf-8")
    assert [e["type"] for e in parse_file(log)] == ["invalid_user", "unparsed", "other"]
