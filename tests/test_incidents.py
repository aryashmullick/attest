from datetime import datetime

from attest.logs.incidents import event_time
from attest.logs.parse import parse_event


def test_event_time_from_prefix():
    e = parse_event("Dec 10 06:55:46 LabSZ sshd[1]: Invalid user bob from 1.2.3.4")
    assert event_time(e) == datetime(2000, 12, 10, 6, 55, 46)   # no year in syslog -> DEFAULT_YEAR


def test_padded_day_still_parses():
    e = parse_event("Dec  9 23:59:59 LabSZ sshd[1]: hi")
    assert event_time(e) == datetime(2000, 12, 9, 23, 59, 59)


def test_gap_in_seconds():
    a = event_time(parse_event("Dec 10 06:55:46 LabSZ sshd[1]: a"))
    b = event_time(parse_event("Dec 10 07:10:00 LabSZ sshd[1]: b"))
    assert (b - a).total_seconds() == 854


def test_gap_across_midnight():
    a = event_time(parse_event("Dec 10 23:58:00 LabSZ sshd[1]: a"))
    b = event_time(parse_event("Dec 11 00:03:00 LabSZ sshd[1]: b"))
    assert (b - a).total_seconds() == 300


def test_unparsed_line_has_no_time():
    assert event_time(parse_event("garbage")) is None


def test_leap_day_parses():
    # would fail with Python's default year 1900, which was not a leap year
    assert event_time(parse_event("Feb 29 12:00:00 LabSZ sshd[1]: hi")) == datetime(2000, 2, 29, 12, 0, 0)


def test_year_can_be_given():
    assert event_time(parse_event("Dec 10 06:55:46 LabSZ sshd[1]: hi"), year=2026).year == 2026
