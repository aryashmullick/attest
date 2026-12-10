from attest.snapshot import load_snapshot, get_passwd_accounts, get_shadow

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


if __name__ == "__main__":
    snap = load_snapshot("samples/weak.json")
    passwd_data = get_passwd_accounts(snap)
    shadow_data = get_shadow(snap)
    assert check_acc_01(passwd_data)["status"] != "pass"
    assert check_acc_02(shadow_data)["status"] != "pass"