import json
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

def get_config_values(snapshot, path, sep = None):
    file_data = snapshot.get("files",{}).get(path,{})
    content : str | None = None
    if file_data.get("status") == "ok":
        content = file_data.get("content")
    elif file_data.get("status") == "not found":
        return {}
    else:
        return None

    data = {}
    if content:
        for x in content.split("\n"):
            x = x.strip()
            if x.startswith("#") or len(x) == 0:
                continue
            spl = x.split(sep,maxsplit=1)
            if len(spl) != 2:
                continue
            data[spl[0].strip()]=spl[1].strip()
    return data