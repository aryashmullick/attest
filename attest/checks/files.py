from attest.snapshot import get_file_meta, load_snapshot

FILE_CHECKS = [
    {"id":"FILE-01","path":"/etc/shadow","owner":"root","mode":"0640","title":"Shadow file locked down (root, 0640 or stricter)"},
    {"id":"FILE-02","path":"/etc/passwd","owner":"root","mode":"0644","title":"Passwd file not writable by others (root, 0644 or stricter)"},
]

def check_file(data,check):
    if not data:
        return {"id":check["id"],"status":"error","evidence":{"path": check["path"], "mode": None, "owner": None},
                "reason":f"Could not read the permissions of {check['path']}."}
    evidence = {"path": check["path"], "mode": data.get("mode"), "owner": data.get("owner")}
    try:
        mode= int(data["mode"],8)
        limit = int(check["mode"],8)
    except (ValueError, TypeError):
        return {"id":check["id"],"status":"error","evidence":evidence,
                "reason":f"The recorded mode of {check['path']} is not a valid permission value."}
    if mode & ~limit == 0 and check["owner"] == data["owner"]:
        return {"id":check["id"],"status":"pass","evidence":evidence,
                "reason":f"{check['path']} is owned by {data['owner']} with mode {data['mode']} (allowed: {check['owner']}, {check['mode']} or stricter)."}
    return {"id":check["id"],"status":"fail","evidence":evidence,
            "reason":f"{check['path']} is owned by {data['owner']} with mode {data['mode']}; required: owner {check['owner']}, mode {check['mode']} or stricter."}


if __name__ == "__main__":
    snap = load_snapshot("samples/weak.json")
    for check in FILE_CHECKS:
        data = get_file_meta(snap,check["path"])
        res = check_file(data,check)
        assert res["status"] != "pass"