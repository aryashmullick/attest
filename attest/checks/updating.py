from attest.snapshot import load_snapshot, get_apt_config

def check_upd_01(data):
    if data is None: return {"id":"UPD-01","status":"error"}
    if data["APT::Periodic::Unattended-Upgrade"] == "1":
        return {"id":"UPD-01","status":"pass"}
    else: 
        return {"id":"UPD-01","status":"fail"}
        


if __name__ == "__main__":
    snap = load_snapshot("samples/weak.json")
    cmd = get_apt_config(snap,"/etc/apt/apt.conf.d/20auto-upgrades")
    print(cmd)