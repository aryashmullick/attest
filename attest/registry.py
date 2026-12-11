import attest.checks.accounts as acc
import attest.checks.files as files
import attest.checks.logging as log
import attest.checks.network as net
import attest.checks.ssh as ssh
import attest.checks.updates as upd
import attest.snapshot as s

REGISTRY = []

for c in ssh.SSH_CHECKS:
    REGISTRY.append({
        "id": c["id"],
        "title": c["title"],
        "run": lambda x, c=c: ssh.check_setting_equals(s.get_sshd_settings(x), c),
    })

REGISTRY += [
    {"id": "SSH-04", "title": "SSH login attempts limited (MaxAuthTries 4 or less)", "run": lambda x: ssh.check_ssh_04(s.get_sshd_settings(x))},
    {"id": "ACC-01", "title": "Only root has UID 0","run": lambda x: acc.check_acc_01(s.get_passwd_accounts(x))},
    {"id": "ACC-02", "title": "No accounts with an empty password", "run": lambda x: acc.check_acc_02(s.get_shadow(x))},
    {"id": "ACC-03", "title": f"Passwords expire within {acc.MAX_PASSWORD_DAYS} days", "run": lambda x: acc.check_acc_03(s.get_config_values(x, acc.LOGIN_DEFS_FILE))},
    {"id": "ACC-04", "title": f"Minimum password length {acc.MIN_PASSWORD_LENGTH}+","run": lambda x: acc.check_acc_04(s.get_config_values(x, acc.PWQUALITY_FILE, "="))},
    {"id": "ACC-05", "title": "sudo always asks for a password (no NOPASSWD)","run": lambda x: acc.check_acc_05(s.get_sudoers_data(x))},
]

for f in files.FILE_CHECKS:
    REGISTRY.append({
        "id": f["id"],
        "title": f["title"],
        "run": lambda x, f=f: files.check_file(s.get_file_meta(x, f["path"]), f),
    })

REGISTRY += [
    {"id": "LOG-02", "title": "Brute-force protection running (fail2ban)",
     "run": lambda x: log.check_log_02(s.get_command(x, log.FAIL2BAN_COMMAND))},
    {"id": "UPD-01", "title": "Automatic security updates enabled",
     "run": lambda x: upd.check_upd_01(s.get_apt_config(x, upd.AUTO_UPGRADES_FILE))},
    {"id": "NET-01", "title": "Firewall on, incoming denied by default",
     "run": lambda x: net.check_net_01(s.get_command_values(x, net.UFW_COMMAND, ":"))},
    {"id": "NET-02", "title": "No unexpected ports open to the network",
     "run": lambda x: net.check_net_02(s.get_listening_ports(x, net.SS_COMMAND))},
    {"id": "NET-03", "title": "Kernel network hardening (SYN cookies on, forwarding off)",
     "run": lambda x: net.check_net_03(s.get_command_values(x, net.SYSCTL_COMMAND, "="))},
]


def run_all(snapshot):
    return [entry["run"](snapshot) for entry in REGISTRY]


if __name__ == "__main__":
    for name in ["weak", "hardened"]:
        snap = s.load_snapshot(f"samples/{name}.json")
        print(name)
        for entry, result in zip(REGISTRY, run_all(snap)):
            print(f"  {result['id']:<7} {result['status']:<6} {entry['title']}")
