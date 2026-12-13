import re

PREFIX = re.compile(r"(?P<month>\S+) +(?P<day>\d+) (?P<time>\S+) (?P<host>\S+) sshd\[(?P<pid>\d+)\]: (?P<message>.*)")
PASSWORD_RE = re.compile(r"Failed password for (?P<invalid>invalid user )? *(?P<user>\S+) from (?P<ip>\S+) .*")
INVALID_USER_RE = re.compile(r"Invalid user *(?P<user>\S+) from (?P<ip>\S+)")
ACCEPTED_RE = re.compile(r"Accepted (?P<method>password|publickey) for (?P<user>\S+) from (?P<ip>\S+) .*")
BREAK_IN_RE = re.compile(r"reverse mapping checking getaddrinfo for \S+ \[(?P<ip>\S+)\] .*")
DISCONNECT_RE = re.compile(r"Received disconnect from (?P<ip>\S+): .*")
MESSAGE_REPEAT_RE = re.compile(r"message repeated (?P<count>\d+) times: \[ Failed password for (?P<invalid>invalid user )? *(?P<user>\S+) from (?P<ip>\S+) .*\]")
PATTERNS = (
    ("failed_password",PASSWORD_RE),
    ("invalid_user",INVALID_USER_RE),
    ("accepted",ACCEPTED_RE),
    ("break_in_attempt",BREAK_IN_RE),
    ("disconnect",DISCONNECT_RE),
    ("failed_password",MESSAGE_REPEAT_RE)
)

def parse_line(line):
    m = PREFIX.match(line)
    if m:
        return m.groupdict()
    else:
        return {"message":None}

def parse_message(message):
    if message is None:
        return {"type":"unparsed","count":1}
    for t, regex in PATTERNS:
        m= regex.match(message)
        if m:
            d = {"type":t,"count":1}
            d.update(m.groupdict())
            d["count"] = int(d["count"])
            if "invalid" in d:
                # the group holds "invalid user " or None; the rules only need yes/no
                d["invalid_user"] = d.pop("invalid") is not None
            return d
    return {"type":"other","count":1}

def parse_event(line):
    """One log line -> one event: the prefix fields (time, host, pid...) plus the message's type and fields."""
    prefix = parse_line(line)
    event = parse_message(prefix["message"])
    if prefix["message"] is None:
        return event
    return {**prefix, **event}

def parse_file(path):
    """Every line of a log file as an event, in order (one event per line, unparsed ones included)."""
    with open(path, "r", encoding="utf-8") as f:
        return [parse_event(line.rstrip("\n")) for line in f]

if __name__ == "__main__":
    from collections import Counter
    events = parse_file("data/logs/OpenSSH_2k.log")
    print(Counter(e["type"] for e in events))
    print(events[0])