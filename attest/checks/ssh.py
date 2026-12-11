import attest.snapshot as s

SSH_CHECKS = [
    {"id":"SSH-01","setting":"permitrootlogin","expected":"no","title":"Root login disabled"},
    {"id":"SSH-02","setting":"passwordauthentication","expected":"no","title":"Password authentication disabled"},
    {"id":"SSH-03","setting":"permitemptypasswords","expected":"no", "title":"Empty passwords not allowed"},
]

def check_setting_equals(ssh_data:dict ,check:dict):
    x = ssh_data.get(check["setting"])
    if x and x == check["expected"]:
        return {"id":check["id"], "status": "pass"}
    elif not x:
        return {"id":check["id"], "status": "error"}
    else:
        return {"id":check["id"], "status": "fail"}


def check_ssh_04(ssh_data: dict):
    x:str | None = ssh_data.get("maxauthtries")
    if x and x.isdigit() and int(x) <= 4:
        return {"id":"SSH-04", "status": "pass"}
    elif not x or not x.isdigit():
        return {"id":"SSH-04", "status": "error"}
    else:
        return {"id":"SSH-04", "status": "fail"}



if __name__ == "__main__":
    snap = s.load_snapshot("samples/weak.json")
    data = s.get_sshd_settings(snap)
    for check in SSH_CHECKS:
        res = check_setting_equals(ssh_data=data,check=check)
        print(res["id"]+": "+res["status"])
    res04 = check_ssh_04(data)
    print(res04["id"]+": "+res04["status"])

