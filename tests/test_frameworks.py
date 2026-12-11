import glob

import pytest
import yaml

with open("data/taxonomy.yaml") as f:
    CONTROL_IDS = {c["id"] for c in yaml.safe_load(f)["controls"]}

FRAMEWORK_FILES = sorted(glob.glob("data/frameworks/*.yaml"))


def load(path):
    with open(path) as f:
        return yaml.safe_load(f)


def test_there_is_at_least_one_framework():
    assert FRAMEWORK_FILES


@pytest.mark.parametrize("path", FRAMEWORK_FILES)
def test_framework_has_metadata(path):
    fw = load(path)["framework"]
    assert fw["id"] and fw["name"] and fw["source"]
    assert isinstance(fw["total_requirements"], int)


@pytest.mark.parametrize("path", FRAMEWORK_FILES)
def test_requirement_ids_are_unique(path):
    ids = [r["id"] for r in load(path)["requirements"]]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("path", FRAMEWORK_FILES)
def test_every_requirement_maps_to_known_controls(path):
    for r in load(path)["requirements"]:
        assert r["controls"], r["id"]
        for cc in r["controls"]:
            assert cc in CONTROL_IDS, f"{r['id']} maps to unknown control {cc}"


@pytest.mark.parametrize("path", FRAMEWORK_FILES)
def test_coverage_never_exceeds_the_framework(path):
    data = load(path)
    assert len(data["requirements"]) <= data["framework"]["total_requirements"]
