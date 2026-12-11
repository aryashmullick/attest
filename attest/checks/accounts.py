from attest.snapshot import load_snapshot, get_passwd_accounts, get_shadow, get_config_values, get_sudoers_data

LOGIN_DEFS_FILE = "/etc/login.defs"
PWQUALITY_FILE = "/etc/security/pwquality.conf"
MAX_PASSWORD_DAYS = 365
MIN_PASSWORD_LENGTH = 14

def check_acc_01(data):
    if data is None:
        return {"id":"ACC-01","status":"error"}
    roots = []
    for e in data:
        if e["uid"] == "0":
            roots.append(e["name"])
    if roots != ["root"]:
        return {"id":"ACC-01","status":"fail"}
    return {"id":"ACC-01","status":"pass"}

def check_acc_02(data):
    if data is None:
        return {"id":"ACC-02","status":"error"}
    if len(data) == 0:
        return {"id":"ACC-02","status":"fail"}
    empty = []
    for name, value in data.items():
        if value == "empty":
            empty.append(name)
    if len(empty) > 0:
        return {"id":"ACC-02","status":"fail"}
    return {"id":"ACC-02","status":"pass"}

def check_acc_03(data):
    if data is None:
        return {"id":"ACC-03","status":"error"}
    if "PASS_MAX_DAYS" not in data:
        return {"id":"ACC-03","status":"fail"}
    if data["PASS_MAX_DAYS"].isdigit() and int(data["PASS_MAX_DAYS"]) <= MAX_PASSWORD_DAYS:
        return {"id":"ACC-03","status":"pass"}
    return {"id":"ACC-03","status":"fail"}

def check_acc_04(data):
    if data is None:
        return {"id":"ACC-04","status":"error"}
    if "minlen" not in data:
        return {"id":"ACC-04","status":"fail"}
    if data["minlen"].isdigit() and int(data["minlen"]) >= MIN_PASSWORD_LENGTH:
        return {"id":"ACC-04","status":"pass"}
    return {"id":"ACC-04","status":"fail"}

def check_acc_05(data):
    if data is None:
        return  {"id":"ACC-05","status":"error"}
    for f, lines in data.items():
        for l in lines:
            if "NOPASSWD" in l:
                return {"id":"ACC-05","status":"fail"}
    return {"id":"ACC-05","status":"pass"}
    
                



if __name__ == "__main__":
    snap = load_snapshot("samples/weak.json")
    passwd_data = get_passwd_accounts(snap)
    shadow_data = get_shadow(snap)
    login_defs_data = get_config_values(snap,"/etc/login.defs")
    pwquality_data = get_config_values(snap,"/etc/security/pwquality.conf",sep="=")
    sudoers_data = get_sudoers_data(snap)
    assert check_acc_01(passwd_data)["status"] != "pass"
    assert check_acc_02(shadow_data)["status"] != "pass"
    assert check_acc_03(login_defs_data)["status"] != "pass"
    assert check_acc_04(pwquality_data)["status"] != "pass"
    assert check_acc_05(sudoers_data)["status"] != "pass"
    