"""Incident rules: one type per incident, first matching rule wins, reason quotes the numbers."""
from attest.logs.incidents import group_incidents
from attest.logs.parse import parse_event
from attest.logs.rules import classify


def ev(sec, message, ip="1.1.1.1"):
    return parse_event(f"Dec 10 06:{sec // 60:02d}:{sec % 60:02d} LabSZ sshd[1]: {message.format(ip=ip)}")


def fails(users, start=0, ip="1.1.1.1"):
    return [ev(start + i, f"Failed password for {u} from {{ip}} port 22 ssh2", ip) for i, u in enumerate(users)]


def incident(events):
    incs = group_incidents(events)
    assert len(incs) == 1
    return incs[0]


def test_brute_force_on_one_user():
    v = classify(incident(fails(["root"] * 12)))
    assert v["type"] == "brute_force" and v["severity"] == "medium"
    assert "12 failures" in v["reason"] and "'root'" in v["reason"]


def test_a_few_stray_usernames_do_not_hide_brute_force():
    # the Loghub case: mostly root, plus several one-off guesses
    v = classify(incident(fails(["root"] * 20 + ["a", "b", "c", "d", "e", "f"])))
    assert v["type"] == "brute_force"


def test_below_ten_failures_is_background():
    assert classify(incident(fails(["root"] * 9)))["type"] == "background"


def test_spraying_spreads_over_many_users():
    v = classify(incident(fails(["a", "b", "c", "d", "e", "f"] * 2)))
    assert v["type"] == "password_spraying" and v["severity"] == "high"


def test_four_users_is_not_spraying():
    assert classify(incident(fails(["a", "b", "c", "d"])))["type"] == "background"


def test_exactly_half_on_one_user_counts_as_brute_force():
    v = classify(incident(fails(["root"] * 5 + ["a", "b", "c", "d", "e"])))
    assert v["type"] == "brute_force"


def test_accepted_after_failures_is_critical():
    events = fails(["alice"] * 5) + [ev(10, "Accepted password for alice from {ip} port 22 ssh2")]
    v = classify(incident(events))
    assert v["type"] == "suspected_compromise" and v["severity"] == "critical"
    assert "after 5 failed attempts" in v["reason"]


def test_compromise_beats_brute_force():
    events = fails(["root"] * 30) + [ev(40, "Accepted password for root from {ip} port 22 ssh2")]
    assert classify(incident(events))["type"] == "suspected_compromise"


def test_accepted_before_failures_is_not_compromise():
    # logged in first, then failed: order matters
    events = [ev(0, "Accepted password for alice from {ip} port 22 ssh2")] + fails(["alice"] * 5, start=1)
    assert classify(incident(events))["type"] != "suspected_compromise"


def test_accepted_with_too_few_failures_is_not_compromise():
    events = fails(["alice"] * 4) + [ev(10, "Accepted password for alice from {ip} port 22 ssh2")]
    assert classify(incident(events))["type"] == "background"


def test_repeated_message_counts_towards_compromise():
    events = fails(["root"]) + [
        ev(2, "message repeated 4 times: [ Failed password for root from {ip} port 22]"),
        ev(3, "Accepted password for root from {ip} port 22 ssh2"),
    ]
    assert classify(incident(events))["type"] == "suspected_compromise"


def test_enumeration_from_invalid_users():
    events = [ev(i, f"Invalid user u{i} from {{ip}}") for i in range(10)]
    v = classify(incident(events))
    assert v["type"] == "user_enumeration" and v["severity"] == "low"


def test_nine_invalid_users_is_background():
    events = [ev(i, f"Invalid user u{i} from {{ip}}") for i in range(9)]
    assert classify(incident(events))["type"] == "background"


def test_username_probing_without_passwords_is_not_spraying():
    # regression: invalid-user lines alone used to count as spraying (0 failures, many usernames)
    events = [ev(i, f"Invalid user u{i} from {{ip}}") for i in range(6)]
    assert classify(incident(events))["type"] == "background"
