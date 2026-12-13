from collections import defaultdict
from datetime import datetime, timedelta

from attest.logs.parse import parse_file

TIME_FORMAT = "%Y %b %d %H:%M:%S"
DEFAULT_YEAR = 2000
GAP = timedelta(minutes=10)


def event_time(event, year=DEFAULT_YEAR):
    if "time" not in event:
        return None
    return datetime.strptime(f"{year} {event['month']} {event['day']} {event['time']}", TIME_FORMAT)


def summarise(ip, events):
    users = {e["user"] for e in events if e["type"] in ("failed_password", "invalid_user")}
    return {
        "ip": ip,
        "start": events[0]["at"],
        "end": events[-1]["at"],
        "events": events,
        "failures": sum(e["count"] for e in events if e["type"] == "failed_password"),
        "invalid_user_events": sum(e["count"] for e in events if e["type"] == "invalid_user"),
        "usernames": sorted(users),
        "accepted": [e for e in events if e["type"] == "accepted"],
        "break_in_attempts": sum(e["count"] for e in events if e["type"] == "break_in_attempt"),
    }


def group_incidents(events, gap=GAP, year=DEFAULT_YEAR):
    by_ip = defaultdict(list)
    for e in events:
        at = event_time(e, year)
        if at is None or "ip" not in e:
            continue
        by_ip[e["ip"]].append({**e, "at": at})

    incidents = []
    for ip, evs in by_ip.items():
        evs.sort(key=lambda e: e["at"])
        current = [evs[0]]
        for e in evs[1:]:
            if e["at"] - current[-1]["at"] > gap:
                incidents.append(summarise(ip, current))
                current = []
            current.append(e)
        incidents.append(summarise(ip, current))

    incidents.sort(key=lambda i: (i["start"], i["ip"]))
    for n, inc in enumerate(incidents, 1):
        inc["id"] = f"INC-{n:03d}"
    return incidents


if __name__ == "__main__":
    incidents = group_incidents(parse_file("data/logs/OpenSSH_2k.log"))
    print(len(incidents), "incidents")
    for inc in sorted(incidents, key=lambda i: -i["failures"])[:8]:
        print(f"{inc['id']} {inc['ip']:<16} {inc['start']:%H:%M:%S}-{inc['end']:%H:%M:%S} "
              f"failures={inc['failures']:<4} users={len(inc['usernames']):<3} "
              f"invalid={inc['invalid_user_events']:<3} accepted={len(inc['accepted'])} events={len(inc['events'])}")
    print("accepted logins:", [(i["id"], i["ip"], i["failures"]) for i in incidents if i["accepted"]])
