import ipaddress

from attest.snapshot import load_snapshot, get_command_values, get_listening_ports

SYSCTL_COMMAND = "sysctl net.ipv4.tcp_syncookies net.ipv4.ip_forward"
UFW_COMMAND = "ufw status verbose"
SS_COMMAND = "ss -tlnp"
ALLOWED_PORTS = {"22"}

def check_net_01(data):
    if not data:
        return {"id":"NET-01","status":"error","evidence":{"command": UFW_COMMAND, "result": None},
                "reason":"ufw could not be queried (not installed, or the scan was not run as root). Another firewall may still be in use."}
    evidence = {"Status": data.get("Status"), "Default": data.get("Default")}
    if data.get("Status") == "active" and data.get("Default") and ('deny (incoming)' in data.get("Default") or 'reject (incoming)' in data.get("Default")):
        return {"id":"NET-01","status":"pass","evidence":evidence,
                "reason":"The ufw firewall is active and blocks incoming connections by default."}
    else:
        return {"id":"NET-01","status":"fail","evidence":evidence,
                "reason":"The firewall is not active, or it does not block incoming connections by default."}


def is_loopback(address):
    try:
        return ipaddress.ip_address(address).is_loopback
    except ValueError:
        return False  

def check_net_02(data):
    if data is None:
        return {"id":"NET-02","status":"error","evidence":{"command": SS_COMMAND, "result": None},
                "reason":"Listening ports could not be read from ss."}
    # include the program name so nobody (human or AI) has to guess what is listening
    exposed = [f"{p['address']}:{p['port']}" + (f" ({p['process']})" if p.get("process") else "")
               for p in data
               if not is_loopback(p["address"]) and p["port"] not in ALLOWED_PORTS]
    evidence = {"unexpected_listeners": exposed, "allowed_ports": sorted(ALLOWED_PORTS)}
    if exposed:
        return {"id":"NET-02","status":"fail","evidence":evidence,
                "reason":f"Services are reachable from the network on ports that are not allowed: {exposed}."}
    return {"id":"NET-02","status":"pass","evidence":evidence,
            "reason":"Only allowed ports are reachable from the network; everything else listens on localhost only."}

def check_net_03(data):
    if not data:
        return {"id":"NET-03","status":"error","evidence":{"command": SYSCTL_COMMAND, "result": None},
                "reason":"The kernel settings could not be read with sysctl."}
    evidence = {"net.ipv4.tcp_syncookies": data.get("net.ipv4.tcp_syncookies"),
                "net.ipv4.ip_forward": data.get("net.ipv4.ip_forward")}
    if data.get("net.ipv4.tcp_syncookies") == "1" and data.get("net.ipv4.ip_forward") == "0":
        return {"id":"NET-03","status":"pass","evidence":evidence,
                "reason":"SYN cookies are on (resists SYN floods) and IP forwarding is off (the machine is not a router)."}
    else:
        return {"id":"NET-03","status":"fail","evidence":evidence,
                "reason":"Required: tcp_syncookies=1 (SYN-flood protection) and ip_forward=0 (not acting as a router)."}


if __name__ == "__main__":
    for name in ["weak", "hardened"]:
        snap = load_snapshot(f"samples/{name}.json")
        print(name, check_net_03(get_command_values(snap, SYSCTL_COMMAND, "=")))
        print(name, check_net_01(get_command_values(snap,UFW_COMMAND,":")))
        print(name, check_net_02(get_listening_ports(snap, SS_COMMAND)))
