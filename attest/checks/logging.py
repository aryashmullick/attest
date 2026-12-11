from attest.snapshot import load_snapshot, get_command

FAIL2BAN_COMMAND = "systemctl is-active fail2ban"

def check_log_02(data):
    if data is None: return {"id":"LOG-02","status":"error"}
    if data["status"] == "ok":
        if data.get("returncode") == 0:
            return {"id":"LOG-02","status":"pass"}
        else:
            return {"id":"LOG-02","status":"fail"}
    else:
        return {"id":"LOG-02","status":"error"}


if __name__ == "__main__":
    snap = load_snapshot("samples/weak.json")
    cmd = get_command(snap,"systemctl is-active fail2ban")
    assert check_log_02(cmd)["status"] != "pass"