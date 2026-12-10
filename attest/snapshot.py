import json
def load_snapshot(path):
    with open(path,"r") as f:
        return json.load(f)

def get_sshd_settings(snapshot):
    sshd_command = snapshot.get("commands", {}).get("sshd -T", {})
    sshd_settings: str | None = None
    # status "ok" only means the command ran; a nonzero returncode means sshd rejected its config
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