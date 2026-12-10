from attest.snapshot import get_apt_config, load_snapshot

AUTO_UPGRADES_FILE = "/etc/apt/apt.conf.d/20auto-upgrades"
UNATTENDED_UPGRADE_KEY = "APT::Periodic::Unattended-Upgrade"


def check_upd_01(data):
    if data is None:
        return {"id": "UPD-01", "status": "error"}
    # File not found or key missing: nothing turns automatic updates on.
    if data.get(UNATTENDED_UPGRADE_KEY) == "1":
        return {"id": "UPD-01", "status": "pass"}
    return {"id": "UPD-01", "status": "fail"}


if __name__ == "__main__":
    for path in ["samples/weak.json", "samples/hardened.json"]:
        snap = load_snapshot(path)
        print(path, check_upd_01(get_apt_config(snap, AUTO_UPGRADES_FILE)))
