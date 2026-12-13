"""Rules: decide each incident's type and severity from its totals. No AI here; the agent later
investigates and explains, but the type and severity always come from these rules."""
from collections import Counter

from attest.logs.incidents import group_incidents
from attest.logs.parse import parse_file

BRUTE_FORCE_MIN_FAILURES = 10
BRUTE_FORCE_TOP_SHARE = 0.5
SPRAY_MIN_USERNAMES = 5
COMPROMISE_MIN_FAILURES = 5
ENUMERATION_MIN_INVALID = 10

SEVERITY = {
    "suspected_compromise": "critical",
    "password_spraying": "high",
    "brute_force": "medium",
    "user_enumeration": "low",
    "background": "info",
}


def failures_by_user(incident):
    c = Counter()
    for e in incident["events"]:
        if e["type"] == "failed_password":
            c[e["user"]] += e["count"]
    return c


def failures_before_first_accept(incident):
    total = 0
    for e in incident["events"]:
        if e["type"] == "accepted":
            return total
        if e["type"] == "failed_password":
            total += e["count"]
    return None


def classify(incident):
    failures = incident["failures"]
    by_user = failures_by_user(incident)
    n_users = len(incident["usernames"])

    before = failures_before_first_accept(incident)
    if before is not None and before >= COMPROMISE_MIN_FAILURES:
        user = incident["accepted"][0]["user"]
        return verdict("suspected_compromise", f"login accepted for '{user}' after {before} failed attempts from {incident['ip']}")

    top_user, top_n = by_user.most_common(1)[0] if by_user else (None, 0)
    share = top_n / failures if failures else 0.0

    sprayed = len(by_user)
    if sprayed >= SPRAY_MIN_USERNAMES and share < BRUTE_FORCE_TOP_SHARE:
        return verdict("password_spraying", f"{failures} failures spread over {sprayed} usernames; the most-tried, '{top_user}', got {share:.0%}")

    if failures >= BRUTE_FORCE_MIN_FAILURES and share >= BRUTE_FORCE_TOP_SHARE:
        return verdict("brute_force",f"{failures} failures, {top_n} of them ({share:.0%}) against '{top_user}'")

    if incident["invalid_user_events"] >= ENUMERATION_MIN_INVALID:
        return verdict("user_enumeration", f"{incident['invalid_user_events']} attempts with usernames that do not exist")

    return verdict("background", f"{failures} failures, {n_users} usernames: below every rule's threshold")


def verdict(kind, reason):
    return {"type": kind, "severity": SEVERITY[kind], "reason": reason}


def classify_all(incidents):
    for inc in incidents:
        inc.update(classify(inc))
    return incidents


if __name__ == "__main__":
    incidents = classify_all(group_incidents(parse_file("data/logs/OpenSSH_2k.log")))
    print(Counter(i["type"] for i in incidents))
    for i in incidents:
        if i["type"] != "background":
            print(f"{i['id']} {i['ip']:<16} {i['severity']:<8} {i['type']:<18} {i['reason']}")
