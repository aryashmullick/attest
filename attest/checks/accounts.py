from attest.snapshot import load_snapshot, get_passwd_accounts, get_shadow, get_config_values, get_sudoers_data

LOGIN_DEFS_FILE = "/etc/login.defs"
PWQUALITY_FILE = "/etc/security/pwquality.conf"
MAX_PASSWORD_DAYS = 365
MIN_PASSWORD_LENGTH = 14

def check_acc_01(data):
    if data is None:
        return {"id":"ACC-01","status":"error","evidence":{"/etc/passwd": None},
                "reason":"/etc/passwd could not be read."}
    roots = []
    for e in data:
        if e["uid"] == "0":
            roots.append(e["name"])
    if roots != ["root"]:
        return {"id":"ACC-01","status":"fail","evidence":{"uid_0_accounts": roots},
                "reason":f"Accounts with UID 0 (full root power): {roots or 'none'}; only 'root' may have UID 0."}
    return {"id":"ACC-01","status":"pass","evidence":{"uid_0_accounts": roots},
            "reason":"Only 'root' has UID 0."}

def check_acc_02(data):
    if data is None:
        return {"id":"ACC-02","status":"error","evidence":{"/etc/shadow": None},
                "reason":"/etc/shadow could not be read (the scan must run as root)."}
    if len(data) == 0:
        return {"id":"ACC-02","status":"fail","evidence":{"accounts_checked": 0},
                "reason":"/etc/shadow lists no accounts, so no password could be confirmed as set."}
    empty = []
    for name, value in data.items():
        if value == "empty":
            empty.append(name)
    if len(empty) > 0:
        return {"id":"ACC-02","status":"fail","evidence":{"empty_password_accounts": empty},
                "reason":f"These accounts have an empty password and can log in without one: {empty}."}
    return {"id":"ACC-02","status":"pass","evidence":{"empty_password_accounts": [], "accounts_checked": len(data)},
            "reason":f"None of the {len(data)} accounts has an empty password."}

def check_acc_03(data):
    if data is None:
        return {"id":"ACC-03","status":"error","evidence":{"PASS_MAX_DAYS": None},
                "reason":f"{LOGIN_DEFS_FILE} could not be read."}
    if "PASS_MAX_DAYS" not in data:
        return {"id":"ACC-03","status":"fail","evidence":{"PASS_MAX_DAYS": None},
                "reason":f"PASS_MAX_DAYS is not set in {LOGIN_DEFS_FILE}, so passwords never expire."}
    v = data["PASS_MAX_DAYS"]
    if v.isdigit() and int(v) <= MAX_PASSWORD_DAYS:
        return {"id":"ACC-03","status":"pass","evidence":{"PASS_MAX_DAYS": v},
                "reason":f"Passwords expire after {v} days (limit {MAX_PASSWORD_DAYS})."}
    return {"id":"ACC-03","status":"fail","evidence":{"PASS_MAX_DAYS": v},
            "reason":f"PASS_MAX_DAYS is {v}; it must be a number of days no greater than {MAX_PASSWORD_DAYS}."}

def check_acc_04(data):
    if data is None:
        return {"id":"ACC-04","status":"error","evidence":{"minlen": None},
                "reason":f"{PWQUALITY_FILE} could not be read."}
    if "minlen" not in data:
        return {"id":"ACC-04","status":"fail","evidence":{"minlen": None},
                "reason":f"minlen is not set in {PWQUALITY_FILE}, so the weak default applies."}
    v = data["minlen"]
    if v.isdigit() and int(v) >= MIN_PASSWORD_LENGTH:
        return {"id":"ACC-04","status":"pass","evidence":{"minlen": v},
                "reason":f"Passwords must be at least {v} characters (required {MIN_PASSWORD_LENGTH})."}
    return {"id":"ACC-04","status":"fail","evidence":{"minlen": v},
            "reason":f"Minimum password length is {v}; at least {MIN_PASSWORD_LENGTH} is required."}

def check_acc_05(data):
    if data is None:
        return  {"id":"ACC-05","status":"error","evidence":{"sudoers": None},
                 "reason":"The sudoers files could not be read (the scan must run as root)."}
    bad = []
    for f, lines in data.items():
        for l in lines:
            if "NOPASSWD" in l:
                bad.append(f"{f}: {l}")
    if bad:
        return {"id":"ACC-05","status":"fail","evidence":{"nopasswd_rules": bad},
                "reason":"These sudo rules grant root without asking for a password."}
    return {"id":"ACC-05","status":"pass","evidence":{"nopasswd_rules": [], "files_checked": list(data)},
            "reason":"No sudo rule skips the password prompt."}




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
    