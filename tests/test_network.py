from attest.checks.network import (
    SS_COMMAND, SYSCTL_COMMAND, UFW_COMMAND, check_net_01, check_net_02, check_net_03, is_loopback,
)
from attest.snapshot import get_command_values, get_listening_ports, load_snapshot


def get_sysctl(snapshot):
    return get_command_values(snapshot, SYSCTL_COMMAND, "=")


def snapshot_with_sysctl(stdout, returncode=0, status="ok"):
    entry = {"status": status, "returncode": returncode, "stdout": stdout, "stderr": ""}
    return {"commands": {SYSCTL_COMMAND: entry}}


def net_03_status(snapshot):
    return check_net_03(get_sysctl(snapshot))["status"]


SAFE = "net.ipv4.tcp_syncookies = 1\nnet.ipv4.ip_forward = 0\n"


# ---------- get_command_values (on sysctl output) ----------

def test_get_sysctl_parses_key_equals_value():
    assert get_sysctl(snapshot_with_sysctl(SAFE)) == {
        "net.ipv4.tcp_syncookies": "1",
        "net.ipv4.ip_forward": "0",
    }


def test_get_sysctl_gives_none_on_nonzero_exit():
    # sysctl exits nonzero if a key doesn't exist: the output can't be trusted
    assert get_sysctl(snapshot_with_sysctl(SAFE, returncode=255)) is None


def test_get_sysctl_gives_none_when_not_installed():
    assert get_sysctl(snapshot_with_sysctl("", status="not installed")) is None


def test_get_sysctl_gives_none_when_never_collected():
    assert get_sysctl({}) is None


# ---------- NET-03: kernel network hardening ----------

def test_syncookies_on_and_forwarding_off_passes():
    assert net_03_status(snapshot_with_sysctl(SAFE)) == "pass"


def test_syncookies_off_fails():
    stdout = "net.ipv4.tcp_syncookies = 0\nnet.ipv4.ip_forward = 0\n"
    assert net_03_status(snapshot_with_sysctl(stdout)) == "fail"


def test_ip_forwarding_on_fails():
    # this is what a default WSL machine looks like
    stdout = "net.ipv4.tcp_syncookies = 1\nnet.ipv4.ip_forward = 1\n"
    assert net_03_status(snapshot_with_sysctl(stdout)) == "fail"


def test_one_setting_missing_fails():
    assert net_03_status(snapshot_with_sysctl("net.ipv4.tcp_syncookies = 1\n")) == "fail"


def test_unexpected_value_fails():
    # deny-by-default: only exactly "1" and "0" pass
    stdout = "net.ipv4.tcp_syncookies = 2\nnet.ipv4.ip_forward = 0\n"
    assert net_03_status(snapshot_with_sysctl(stdout)) == "fail"


def test_nonzero_exit_is_an_error():
    assert net_03_status(snapshot_with_sysctl(SAFE, returncode=255)) == "error"


def test_empty_output_is_an_error():
    assert net_03_status(snapshot_with_sysctl("")) == "error"


def test_command_never_collected_is_an_error():
    result = check_net_03(get_sysctl({}))
    assert (result["id"], result["status"]) == ("NET-03", "error")


# ---------- The sample files ----------

def test_weak_sample_fails_net_03():
    assert net_03_status(load_snapshot("samples/weak.json")) == "fail"


def test_hardened_sample_passes_net_03():
    assert net_03_status(load_snapshot("samples/hardened.json")) == "pass"


# ---------- NET-01: ufw firewall on, incoming denied by default ----------

def snapshot_with_ufw(stdout, returncode=0, status="ok"):
    entry = {"status": status, "returncode": returncode, "stdout": stdout, "stderr": ""}
    return {"commands": {UFW_COMMAND: entry}}


def net_01_status(snapshot):
    return check_net_01(get_command_values(snapshot, UFW_COMMAND, ":"))["status"]


def ufw_output(status="active", default="deny (incoming), allow (outgoing), deny (routed)"):
    text = f"Status: {status}\n"
    if default is not None:
        text += f"Default: {default}\n"
    # the rule table has no ':' so the parser skips it
    text += "\nTo                         Action      From\n--                         ------      ----\n"
    text += "22/tcp                     ALLOW IN    Anywhere\n"
    return text


def test_get_command_values_reads_ufw_and_skips_the_rule_table():
    data = get_command_values(snapshot_with_ufw(ufw_output()), UFW_COMMAND, ":")
    assert data == {
        "Status": "active",
        "Default": "deny (incoming), allow (outgoing), deny (routed)",
    }


def test_active_with_deny_incoming_passes():
    assert net_01_status(snapshot_with_ufw(ufw_output())) == "pass"


def test_active_with_reject_incoming_passes():
    # reject blocks too; it just tells the sender "no" instead of staying silent
    stdout = ufw_output(default="reject (incoming), allow (outgoing), disabled (routed)")
    assert net_01_status(snapshot_with_ufw(stdout)) == "pass"


def test_inactive_firewall_fails():
    assert net_01_status(snapshot_with_ufw("Status: inactive\n")) == "fail"


def test_inactive_fails_even_with_a_safe_default():
    assert net_01_status(snapshot_with_ufw(ufw_output(status="inactive"))) == "fail"


def test_allow_incoming_fails():
    stdout = ufw_output(default="allow (incoming), allow (outgoing), disabled (routed)")
    assert net_01_status(snapshot_with_ufw(stdout)) == "fail"


def test_deny_outgoing_is_not_mistaken_for_deny_incoming():
    stdout = ufw_output(default="allow (incoming), deny (outgoing), disabled (routed)")
    assert net_01_status(snapshot_with_ufw(stdout)) == "fail"


def test_missing_default_line_fails():
    assert net_01_status(snapshot_with_ufw(ufw_output(default=None))) == "fail"


def test_ufw_not_installed_is_an_error():
    # no ufw doesn't prove no firewall (nftables/iptables could be in use): we couldn't look
    assert net_01_status(snapshot_with_ufw("", status="not installed")) == "error"


def test_ufw_nonzero_exit_is_an_error():
    # e.g. run without root: "ERROR: You need to be root to run this script"
    assert net_01_status(snapshot_with_ufw("", returncode=1)) == "error"


def test_ufw_never_collected_is_an_error():
    result = check_net_01(get_command_values({}, UFW_COMMAND, ":"))
    assert (result["id"], result["status"]) == ("NET-01", "error")


def test_weak_sample_fails_net_01():
    assert net_01_status(load_snapshot("samples/weak.json")) == "fail"


def test_hardened_sample_passes_net_01():
    assert net_01_status(load_snapshot("samples/hardened.json")) == "pass"


# ---------- NET-02: no unexpected ports open to the network ----------

SS_HEADER = "State  Recv-Q Send-Q Local Address:Port  Peer Address:Port Process\n"


def ss_line(local):
    return f"LISTEN 0      128   {local}   0.0.0.0:*     users:((\"x\",pid=1,fd=3))\n"


def snapshot_with_ss(stdout, returncode=0, status="ok"):
    entry = {"status": status, "returncode": returncode, "stdout": stdout, "stderr": ""}
    return {"commands": {SS_COMMAND: entry}}


def listening(*locals_):
    return snapshot_with_ss(SS_HEADER + "".join(ss_line(l) for l in locals_))


def net_02_status(snapshot):
    return check_net_02(get_listening_ports(snapshot, SS_COMMAND))["status"]


def test_parser_splits_ipv4_address_and_port():
    assert get_listening_ports(listening("0.0.0.0:22"), SS_COMMAND) == [{"address": "0.0.0.0", "port": "22", "process": "x"}]


def test_parser_splits_ipv6_at_the_last_colon():
    assert get_listening_ports(listening("[::]:22"), SS_COMMAND) == [{"address": "::", "port": "22", "process": "x"}]


def test_parser_strips_interface_name():
    assert get_listening_ports(listening("127.0.0.53%lo:53"), SS_COMMAND) == [{"address": "127.0.0.53", "port": "53", "process": "x"}]


def test_parser_header_only_means_nothing_listening():
    assert get_listening_ports(snapshot_with_ss(SS_HEADER), SS_COMMAND) == []


def test_parser_gives_none_without_the_header():
    # empty or unexpected output: we can't tell "nothing listening" from "didn't work"
    assert get_listening_ports(snapshot_with_ss(""), SS_COMMAND) is None


def test_parser_gives_none_on_nonzero_exit():
    assert get_listening_ports(snapshot_with_ss(SS_HEADER, returncode=1), SS_COMMAND) is None


def test_is_loopback_accepts_only_this_machine():
    assert is_loopback("127.0.0.1")
    assert is_loopback("127.0.0.53")
    assert is_loopback("::1")
    assert not is_loopback("0.0.0.0")
    assert not is_loopback("::")
    assert not is_loopback("192.168.1.5")  # private network is still a network
    assert not is_loopback("*")            # unreadable: assume exposed


def test_only_ssh_listening_passes():
    assert net_02_status(listening("0.0.0.0:22", "[::]:22")) == "pass"


def test_nothing_listening_passes():
    assert net_02_status(snapshot_with_ss(SS_HEADER)) == "pass"


def test_telnet_on_all_interfaces_fails():
    assert net_02_status(listening("0.0.0.0:22", "0.0.0.0:23")) == "fail"


def test_database_on_ipv6_any_fails():
    assert net_02_status(listening("[::]:3306")) == "fail"


def test_database_on_private_address_fails():
    assert net_02_status(listening("192.168.1.5:3306")) == "fail"


def test_star_address_counts_as_exposed():
    assert net_02_status(listening("*:8080")) == "fail"


def test_localhost_only_services_are_ignored():
    assert net_02_status(listening("127.0.0.53%lo:53", "127.0.0.1:3306", "[::1]:5432")) == "pass"


def test_ss_not_installed_is_an_error():
    assert net_02_status(snapshot_with_ss("", status="not installed")) == "error"


def test_ss_never_collected_is_an_error():
    result = check_net_02(get_listening_ports({}, SS_COMMAND))
    assert (result["id"], result["status"]) == ("NET-02", "error")


def test_weak_sample_fails_net_02():
    assert net_02_status(load_snapshot("samples/weak.json")) == "fail"


def test_hardened_sample_passes_net_02():
    assert net_02_status(load_snapshot("samples/hardened.json")) == "pass"


def test_parser_reads_the_program_name():
    out = get_listening_ports(load_snapshot("samples/weak.json"), SS_COMMAND)
    assert {"address": "0.0.0.0", "port": "23", "process": "inetd"} in out


def test_program_name_missing_without_root_is_none():
    # without sudo, ss prints no Process column
    stdout = SS_HEADER + "LISTEN 0      128   0.0.0.0:22   0.0.0.0:*\n"
    assert get_listening_ports(snapshot_with_ss(stdout), SS_COMMAND) == [{"address": "0.0.0.0", "port": "22", "process": None}]


def test_net_02_evidence_names_the_program():
    r = check_net_02(get_listening_ports(load_snapshot("samples/weak.json"), SS_COMMAND))
    assert sorted(r["evidence"]["unexpected_listeners"]) == ["0.0.0.0:23 (inetd)", "0.0.0.0:3306 (mysqld)"]
