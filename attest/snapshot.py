import json
def load_snapshot(path):
    with open(path,"r") as f:
        return json.load(f)

def get_sshd_settings(snapshot):
    sshd_settings: str | None = snapshot.get("sshd_settings", None)
    data = {}
    if sshd_settings:
        for x in sshd_settings.split("\n"):
            spl = x.split(maxsplit=1)
            if len(spl) <= 1:
                continue
            data[spl[0]] = spl[1]
    return data