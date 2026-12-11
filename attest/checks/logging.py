from attest.snapshot import load_snapshot, get_command

FAIL2BAN_COMMAND = "systemctl is-active fail2ban"

def check_log_02(data):
    if data is None:
        return {"id":"LOG-02","status":"error","evidence":{"command": FAIL2BAN_COMMAND, "result": None},
                "reason":"systemctl could not be run, so fail2ban's state is unknown."}
    evidence = {"command": FAIL2BAN_COMMAND, "returncode": data.get("returncode"), "stdout": (data.get("stdout") or "").strip()}
    if data["status"] == "ok":
        if data.get("returncode") == 0:
            return {"id":"LOG-02","status":"pass","evidence":evidence,
                    "reason":"fail2ban is running and will ban repeated failed logins."}
        else:
            return {"id":"LOG-02","status":"fail","evidence":evidence,
                    "reason":"fail2ban is not running (or not installed), so password guessing is never blocked."}
    else:
        return {"id":"LOG-02","status":"error","evidence":evidence,
                "reason":"systemctl could not be run, so fail2ban's state is unknown."}


if __name__ == "__main__":
    snap = load_snapshot("samples/weak.json")
    cmd = get_command(snap,"systemctl is-active fail2ban")
    assert check_log_02(cmd)["status"] != "pass"