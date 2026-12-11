import attest.snapshot as s

SSH_CHECKS = [
    {"id":"SSH-01","setting":"permitrootlogin","expected":"no","title":"Root login disabled"},
    {"id":"SSH-02","setting":"passwordauthentication","expected":"no","title":"Password authentication disabled"},
    {"id":"SSH-03","setting":"permitemptypasswords","expected":"no", "title":"Empty passwords not allowed"},
]

def check_setting_equals(ssh_data:dict ,check:dict):
    x = ssh_data.get(check["setting"])
    if x and x == check["expected"]:
        return {"id":check["id"], "status": "pass","evidence":{check["setting"]: x},"reason":f"{check["title"]} ({check["setting"]}={x}); hence pass."}
    elif not x:
        return {"id":check["id"], "status": "error","evidence": {check["setting"]: None}, "reason": f"sshd -T did not report {check["setting"]} (sshd not installed, or the scan was not run as root)."}
    else:
        return {"id":check["id"], "status": "fail","evidence":{check["setting"]: x},"reason":f"{check["title"]} not followed. ({check["setting"]}={x}); only '{check["expected"]}' passes."}


def check_ssh_04(ssh_data: dict):
    x:str | None = ssh_data.get("maxauthtries")
    if x and x.isdigit() and int(x) <= 4:
        return {"id":"SSH-04", "status": "pass", "evidence": {"maxauthtries": x},
                "reason": f"Each SSH connection allows at most {x} password attempts (4 or fewer required)."}
    elif not x or not x.isdigit():
        return {"id":"SSH-04", "status": "error", "evidence": {"maxauthtries": x},
                "reason": "sshd -T did not report a numeric maxauthtries (sshd not installed, or the scan was not run as root)."}
    else:
        return {"id":"SSH-04", "status": "fail", "evidence": {"maxauthtries": x},
                "reason": f"Each SSH connection allows {x} password attempts; at most 4 passes."}



if __name__ == "__main__":
    snap = s.load_snapshot("samples/weak.json")
    data = s.get_sshd_settings(snap)
    for check in SSH_CHECKS:
        res = check_setting_equals(ssh_data=data,check=check)
        print(res["id"]+": "+res["status"])
    res04 = check_ssh_04(data)
    print(res04["id"]+": "+res04["status"])

