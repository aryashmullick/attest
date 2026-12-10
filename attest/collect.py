import json
import os
import subprocess
from typing import Any

from attest.checks.ssh import SSH_CHECKS, check_setting_equals, check_ssh_04
from attest.snapshot import get_sshd_settings


def collect():
    snapshot : dict[str, Any] = {"errors": {}}
    try:
        result = subprocess.run(["sshd", "-T"], capture_output=True, text=True)
        if result.returncode == 0:
            snapshot["sshd_settings"] = result.stdout
        else:
            snapshot["errors"]["sshd -T"] = result.stderr.strip() or f"exit code {result.returncode}"
    except FileNotFoundError:
        snapshot["errors"]["sshd -T"] = "not installed"
    return snapshot


if __name__ == "__main__":
    snapshot = collect()

    os.makedirs("snapshots", exist_ok=True)
    with open("snapshots/local.json", "w") as f:
        json.dump(snapshot, f, indent=2)
    print("Saved snapshots/local.json")

    settings = get_sshd_settings(snapshot)
    for check in SSH_CHECKS:
        result = check_setting_equals(ssh_data=settings, check=check)
        print(result["id"] + ": " + result["status"])
    result = check_ssh_04(settings)
    print(result["id"] + ": " + result["status"])
