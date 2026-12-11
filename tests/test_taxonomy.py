import yaml

from attest.registry import REGISTRY

with open("data/taxonomy.yaml") as f:
    CONTROLS = yaml.safe_load(f)["controls"]

REGISTERED = {e["id"] for e in REGISTRY}


def test_control_ids_are_unique():
    ids = [c["id"] for c in CONTROLS]
    assert len(ids) == len(set(ids))


def test_every_control_has_a_name_a_goal_and_checks():
    for c in CONTROLS:
        assert c["name"].strip() and c["goal"].strip() and c["checks"], c["id"]


def test_taxonomy_only_names_checks_that_exist():
    for c in CONTROLS:
        for check_id in c["checks"]:
            assert check_id in REGISTERED, f"{c['id']} names unknown check {check_id}"


def test_every_check_supports_at_least_one_control():
    used = {check_id for c in CONTROLS for check_id in c["checks"]}
    assert REGISTERED - used == set()
