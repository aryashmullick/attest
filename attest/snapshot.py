import json
import posixpath
import re  # snapshot paths are always Linux paths, whatever OS reads the snapshot
def load_snapshot(path):
    with open(path,"r") as f:
        return json.load(f)

def get_sshd_settings(snapshot):
    sshd_command = snapshot.get("commands", {}).get("sshd -T", {})
    sshd_settings: str | None = None
    if sshd_command.get("status") == "ok" and sshd_command.get("returncode", 0) == 0:
        sshd_settings = sshd_command.get("stdout")
    data = {}
    if sshd_settings:
        for x in sshd_settings.split("\n"):
            spl = x.split(maxsplit=1)
            if len(spl) <= 1:
                continue
            data[spl[0]] = spl[1]
    return data

def get_passwd_accounts(snapshot):
    passwd_data = snapshot.get("files", {}).get("/etc/passwd",{})
    content: str|None = None
    if passwd_data.get("status") == "ok":
        content = passwd_data.get("content")
    else:
        return None
    data = []
    if content:
        for x in content.split("\n"):
            spl = x.split(":")
            if len(spl) <= 2:
                continue
            data.append({"name":spl[0],"uid":spl[2]})
    return data

def get_shadow(snapshot):
    shadow_data = snapshot.get("shadow",{})
    accounts: dict | None = None
    if shadow_data.get("status") == "ok":
        accounts = shadow_data.get("accounts")
    else:
        return None
    return accounts

def _parse_key_values(text, sep=None):
    data = {}
    if text:
        for x in text.split("\n"):
            x = x.strip()
            if x.startswith("#") or len(x) == 0:
                continue
            spl = x.split(sep,maxsplit=1)
            if len(spl) != 2:
                continue
            data[spl[0].strip()]=spl[1].strip()
    return data

def get_config_values(snapshot, path, sep = None):
    file_data = snapshot.get("files",{}).get(path,{})
    if file_data.get("status") == "ok":
        return _parse_key_values(file_data.get("content"), sep)
    elif file_data.get("status") == "not found":
        return {}
    else:
        return None


def _sudoers_file_read_helper(snapshot,f):
    file_data = snapshot.get("files",{}).get(f,{})
    data = []
    content : str | None = None
    if file_data.get("status") == "ok":
        content = file_data.get("content")
    elif file_data.get("status") == "not found":
        return None
    else:
        return None
    if content:
        for x in content.split("\n"):
            x = x.strip()
            if x.startswith("#") or len(x) == 0:
                continue
            data.append(x)
    return data

def get_sudoers_data(snapshot):
    dir_data = snapshot.get("dirs",{}).get("/etc/sudoers.d",{})
    entries : list | None = None
    if dir_data.get("status") == "ok":
        entries = dir_data.get("entries")
    elif dir_data.get("status") == "not found":
        pass
    else:
        return None

    sudoers= _sudoers_file_read_helper(snapshot,"/etc/sudoers")
    if sudoers is None:
        return None
    file_entries = {"/etc/sudoers":sudoers}
    if entries:
        for f in entries:
            f_clean_data = _sudoers_file_read_helper(snapshot,posixpath.join("/etc/sudoers.d", f))
            if f_clean_data is None:
                return None
            file_entries[posixpath.join("/etc/sudoers.d", f)] = f_clean_data
    return file_entries

def get_file_meta(snapshot, path):
    file_data = snapshot.get("files",{}).get(path,{})
    if "mode" in file_data:
        return {"mode":file_data.get("mode"),"owner":file_data.get("owner")}
    return None


def get_command(snapshot, cmd_string):
    cmd_data = snapshot.get("commands",{}).get(cmd_string,{})
    if cmd_data.get("status") == "ok":
        return cmd_data
    else:
        return None

def get_command_values(snapshot, cmd_string, sep=None):
    """Like get_config_values, but for a command's output. None if the command didn't run cleanly."""
    cmd = get_command(snapshot, cmd_string)
    if cmd is None or cmd.get("returncode") != 0:
        return None
    return _parse_key_values(cmd.get("stdout"), sep)

def get_listening_ports(snapshot, cmd_string):
    cmd = get_command(snapshot, cmd_string)
    if cmd is None or cmd.get("returncode") != 0:
        return None
    lines = (cmd.get("stdout") or "").split("\n")
    if not lines[0].startswith("State"):
        return None  
    ports = []
    for line in lines[1:]:
        parts = line.split()
        if len(parts) < 4 or parts[0] != "LISTEN":
            continue
        local = parts[3].rsplit(":", 1)  
        if len(local) != 2:
            continue
        address = local[0].split("%")[0].strip("[]")
        # program name from the Process column: users:(("sshd",pid=812,fd=3)) -> sshd
        # ss only shows it when run as root, so it may be missing (None)
        m = re.search(r'users:\(\("([^"]+)"', line)
        ports.append({"address": address, "port": local[1], "process": m.group(1) if m else None})
    return ports

def get_apt_config(snapshot,path):
    config = get_config_values(snapshot,path)
    if not config:  
        return config
    data = {}
    for k,v in config.items():
        data[k.strip("\";")] = v.strip("\";")
    return data


