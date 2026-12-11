import datetime
import json
import os
import re
import socket
import subprocess
import pwd
import sys

META = ["/etc/shadow"]

FILES = [
    "/etc/passwd",                               # ACC-01, FILE-02
    "/etc/shadow",                               # FILE-01 (meta only; read_file skips content)
    "/etc/login.defs",                           # ACC-03
    "/etc/security/pwquality.conf",              # ACC-04
    "/etc/sudoers",                              # ACC-05
    "/etc/apt/apt.conf.d/20auto-upgrades",       # UPD-01
]

COMMANDS = [
    ["sshd", "-T"],                                            # SSH-01..04
    ["ufw", "status", "verbose"],                              # NET-01
    ["ss", "-tlnp"],                                           # NET-02
    ["sysctl", "net.ipv4.tcp_syncookies", "net.ipv4.ip_forward"],  # NET-03
    ["systemctl", "is-active", "fail2ban"],                    # LOG-02
]

DIRS = ["/etc/sudoers.d"] 

def read_file(path):
    data = {"status":"unknown error"}
    try:
        if path not in META:
            with open(path,"r") as f:
                data= {"status":"ok","content":f.read()}
        else:
            data["status"] = "meta only"
    except FileNotFoundError:
        return {"status":"not found"}
    except PermissionError:
        data["status"] = "permission denied"

    st = os.stat(path)
    perm_bits = f"{st.st_mode & 0o7777:04o}"
    owner = pwd.getpwuid(st.st_uid).pw_name # type: ignore
    data["mode"] =perm_bits
    data["owner"] = owner
    return data


def run_command(cmd_list):
    data = {"status":"unknown error","stdout":"","stderr":""}
    try:
        result = subprocess.run(cmd_list,capture_output=True,text=True)
        data["stdout"] = result.stdout
        data["status"] = "ok"
        data["returncode"] = result.returncode # type: ignore
        if result.returncode == 0:
            data["stderr"] = result.stderr
        else:
            data["stderr"] = result.stderr.strip() or f"exit code {result.returncode}"
    except FileNotFoundError:
        return {"status":"not installed"}
    return data

def read_shadow():
    data = {}
    vals = {"":"empty","!":"locked","*":"locked"}
    try:
        with open("/etc/shadow","r") as f:
            for i in f.readlines():
                spl = i.split(":")
                if len(spl) >= 2:
                    data[spl[0]] = vals.get(spl[1][0:1],"set")
        return {"status":"ok","accounts":data}
    except PermissionError:
        return {"status":"permission denied"}
    except FileNotFoundError:
            return {"status":"not found"}


def collect():

    snapshot = {"meta":{},"files":{},"commands":{},"shadow":{},"dirs":{}}
    snapshot["meta"]["hostname"] = socket.gethostname()
    snapshot["meta"]["timestamp"] = datetime.datetime.now().isoformat()

    for f in FILES:
        data = read_file(f)
        snapshot["files"][f] = data

    for c in COMMANDS:
        data = run_command(c)
        snapshot["commands"][" ".join(c)] = data

    snapshot["shadow"] = read_shadow()

    for d in DIRS:
        try:
            lsdir = os.listdir(d)
            snapshot["dirs"][d] = {"status":"ok","entries":lsdir}
            for i in lsdir:
                data = read_file(os.path.join(d,i))
                snapshot["files"][os.path.join(d,i)] = data
        except FileNotFoundError:
            snapshot["dirs"][d] = {"status":"not found"}
        except PermissionError:
            snapshot["dirs"][d] = {"status":"permission denied"}
    return snapshot


if __name__ == "__main__":
    snapshot = collect()
    os.makedirs("snapshots", exist_ok=True)
    path = "snapshots/local.json"
    pattern = "[A-Za-z0-9_-]+"
    if len(sys.argv) == 2:
        if re.fullmatch(pattern, sys.argv[1]):
            path = f"snapshots/{sys.argv[1]}.json"
        else:
            print("ERROR: filename should only contain alphanumeric characters")
            sys.exit(2)
    elif len(sys.argv) > 2:
        print("ERROR. Correct usage: python -m attest.collect (filename)")
        sys.exit(1)
    with open(path, "w") as f:
        json.dump(snapshot, f, indent=2)
    print("Saved to",path)

    # print(read_file("/etc/shadow"))
    # print(read_file("samples/hardened.json"))
    # print(read_file("es.sj"))
    
    # print(read_shadow())

    # settings = get_sshd_settings(snapshot)
    # for check in SSH_CHECKS:
    #     result = check_setting_equals(ssh_data=settings, check=check)
    #     print(result["id"] + ": " + result["status"])
    # result = check_ssh_04(settings)
    # print(result["id"] + ": " + result["status"])
