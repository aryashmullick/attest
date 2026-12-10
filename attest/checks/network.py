from attest.snapshot import load_snapshot, get_command_values

SYSCTL_COMMAND = "sysctl net.ipv4.tcp_syncookies net.ipv4.ip_forward"

def check_net_03(data):
    if not data:
        return {"id":"NET-03","status":"error"}
    if data.get("net.ipv4.tcp_syncookies") == "1" and data.get("net.ipv4.ip_forward") == "0":
        return {"id":"NET-03","status":"pass"}
    else:
        return {"id":"NET-03","status":"fail"}

if __name__ == "__main__":
    for name in ["weak", "hardened"]:
        snap = load_snapshot(f"samples/{name}.json")
        print(name, check_net_03(get_command_values(snap, SYSCTL_COMMAND, "=")))
