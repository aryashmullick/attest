from attest.snapshot import get_apt_config, load_snapshot

AUTO_UPGRADES_FILE = "/etc/apt/apt.conf.d/20auto-upgrades"
UNATTENDED_UPGRADE_KEY = "APT::Periodic::Unattended-Upgrade"


def check_upd_01(data):
    if data is None:
        return {"id": "UPD-01", "status": "error", "evidence": {UNATTENDED_UPGRADE_KEY: None},
                "reason": f"{AUTO_UPGRADES_FILE} could not be read."}
    # File not found or key missing: nothing turns automatic updates on.
    v = data.get(UNATTENDED_UPGRADE_KEY)
    if v == "1":
        return {"id": "UPD-01", "status": "pass", "evidence": {UNATTENDED_UPGRADE_KEY: v},
                "reason": "Security updates install automatically every day."}
    return {"id": "UPD-01", "status": "fail", "evidence": {UNATTENDED_UPGRADE_KEY: v},
            "reason": f"{UNATTENDED_UPGRADE_KEY} is {v!r} in {AUTO_UPGRADES_FILE}; only \"1\" turns automatic security updates on."}


if __name__ == "__main__":
    for path in ["samples/weak.json", "samples/hardened.json"]:
        snap = load_snapshot(path)
        print(path, check_upd_01(get_apt_config(snap, AUTO_UPGRADES_FILE)))
