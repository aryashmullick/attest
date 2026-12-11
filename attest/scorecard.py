import glob
import os

import yaml

from attest.mapping import control_results, requirement_results

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def _load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_controls():
    return _load_yaml(os.path.join(DATA_DIR, "taxonomy.yaml"))["controls"]


def load_frameworks():
    return [_load_yaml(p) for p in sorted(glob.glob(os.path.join(DATA_DIR, "frameworks", "*.yaml")))]


def count(statuses):
    counts = {}
    for st in statuses:
        counts[st] = counts.get(st, 0) + 1
    return counts


def build(check_results, controls=None, frameworks=None):
    controls = load_controls() if controls is None else controls
    frameworks = load_frameworks() if frameworks is None else frameworks
    ctl = control_results(check_results, controls)
    cards = []
    for fw in frameworks:
        reqs = requirement_results(ctl, fw["requirements"])
        cards.append({
            "id": fw["framework"]["id"],
            "name": fw["framework"]["name"],
            "total_requirements": fw["framework"]["total_requirements"],
            "assessed": len(reqs),
            "counts": count(reqs.values()),
            "requirements": reqs,
            "texts": {r["id"]: r["text"] for r in fw["requirements"]},
        })
    return {"controls": ctl, "frameworks": cards}
