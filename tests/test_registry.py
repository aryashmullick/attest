from attest.registry import REGISTRY, run_all
from attest.snapshot import load_snapshot

CORE_IDS = [
    "SSH-01", "SSH-02", "SSH-03", "SSH-04",
    "ACC-01", "ACC-02", "ACC-03", "ACC-04", "ACC-05",
    "FILE-01", "FILE-02",
    "LOG-02", "UPD-01",
    "NET-01", "NET-02", "NET-03",
]


def test_every_core_check_is_registered_exactly_once():
    assert sorted(e["id"] for e in REGISTRY) == sorted(CORE_IDS)


def test_every_entry_has_a_title():
    for e in REGISTRY:
        assert e["title"].strip(), e["id"]


def test_each_entry_runs_the_check_it_is_named_after():
    # catches the lambda-in-a-loop trap: every SSH entry running SSH-03's rule
    results = run_all(load_snapshot("samples/weak.json"))
    assert [r["id"] for r in results] == [e["id"] for e in REGISTRY]


def test_weak_sample_fails_everything():
    assert {r["status"] for r in run_all(load_snapshot("samples/weak.json"))} == {"fail"}


def test_hardened_sample_passes_everything():
    assert {r["status"] for r in run_all(load_snapshot("samples/hardened.json"))} == {"pass"}


def test_empty_snapshot_gives_errors_not_crashes_or_passes():
    # nothing collected: every check must say "couldn't look", never "pass"
    assert {r["status"] for r in run_all({})} == {"error"}
