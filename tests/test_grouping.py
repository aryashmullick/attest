"""Grouping events into incidents: per IP, split on a quiet spell longer than 10 minutes."""
from attest.logs.incidents import group_incidents
from attest.logs.parse import parse_event


def line(time, message, day=10):
    return parse_event(f"Dec {day} {time} LabSZ sshd[1]: {message}")


def fail(time, ip="1.1.1.1", user="root", day=10):
    return line(time, f"Failed password for {user} from {ip} port 22 ssh2", day)


def test_one_ip_close_together_is_one_incident():
    incs = group_incidents([fail("06:00:00"), fail("06:05:00"), fail("06:14:59")])
    assert len(incs) == 1
    assert incs[0]["failures"] == 3


def test_quiet_spell_over_ten_minutes_splits():
    incs = group_incidents([fail("06:00:00"), fail("06:10:01")])
    assert len(incs) == 2


def test_exactly_ten_minutes_does_not_split():
    assert len(group_incidents([fail("06:00:00"), fail("06:10:00")])) == 1


def test_gap_is_measured_from_previous_event_not_first():
    # a slow attacker, one try every 9 minutes for 45 minutes, is still one incident
    times = ["06:00:00", "06:09:00", "06:18:00", "06:27:00", "06:36:00", "06:45:00"]
    incs = group_incidents([fail(t) for t in times])
    assert len(incs) == 1 and incs[0]["failures"] == 6


def test_different_ips_never_share_an_incident():
    incs = group_incidents([fail("06:00:00", ip="1.1.1.1"), fail("06:00:01", ip="2.2.2.2")])
    assert sorted(i["ip"] for i in incs) == ["1.1.1.1", "2.2.2.2"]


def test_events_out_of_order_are_sorted_by_time():
    incs = group_incidents([fail("06:05:00"), fail("06:00:00")])
    assert [e["time"] for e in incs[0]["events"]] == ["06:00:00", "06:05:00"]


def test_gap_across_midnight():
    incs = group_incidents([fail("23:58:00", day=10), fail("00:03:00", day=11)])
    assert len(incs) == 1


def test_repeated_failures_are_summed_by_count():
    incs = group_incidents([
        fail("06:00:00"),
        line("06:00:05", "message repeated 5 times: [ Failed password for root from 1.1.1.1 port 22]"),
    ])
    assert incs[0]["failures"] == 6


def test_totals():
    incs = group_incidents([
        line("06:00:00", "Invalid user bob from 1.1.1.1"),
        fail("06:00:01", user="bob"),
        fail("06:00:02", user="alice"),
        line("06:00:03", "reverse mapping checking getaddrinfo for x [1.1.1.1] failed - POSSIBLE BREAK-IN ATTEMPT!"),
        line("06:00:04", "Accepted password for alice from 1.1.1.1 port 22 ssh2"),
        line("06:00:05", "Received disconnect from 1.1.1.1: 11: Bye Bye [preauth]"),
    ])
    inc = incs[0]
    assert inc["failures"] == 2
    assert inc["invalid_user_events"] == 1
    assert inc["usernames"] == ["alice", "bob"]
    assert len(inc["accepted"]) == 1 and inc["accepted"][0]["user"] == "alice"
    assert inc["break_in_attempts"] == 1
    assert len(inc["events"]) == 6          # disconnects stay in the timeline as evidence


def test_events_without_ip_or_time_are_left_out():
    events = [fail("06:00:00"), parse_event("garbage"),
              line("06:00:01", "pam_unix(sshd:auth): check pass; user unknown")]
    incs = group_incidents(events)
    assert len(incs) == 1 and len(incs[0]["events"]) == 1


def test_ids_follow_start_time():
    incs = group_incidents([fail("07:00:00", ip="2.2.2.2"), fail("06:00:00", ip="1.1.1.1")])
    assert [(i["id"], i["ip"]) for i in incs] == [("INC-001", "1.1.1.1"), ("INC-002", "2.2.2.2")]


def test_start_and_end():
    inc = group_incidents([fail("06:00:00"), fail("06:03:00")])[0]
    assert (inc["end"] - inc["start"]).total_seconds() == 180


def test_no_events_no_incidents():
    assert group_incidents([]) == []
