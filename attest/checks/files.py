from attest.snapshot import get_file_meta, load_snapshot

FILE_CHECKS = [
    {"id":"FILE-01","path":"/etc/shadow","owner":"root","mode":"0640","title":"Shadow file locked down (root, 0640 or stricter)"},
    {"id":"FILE-02","path":"/etc/passwd","owner":"root","mode":"0644","title":"Passwd file not writable by others (root, 0644 or stricter)"},
]

def check_file(data,check):
    if not data:
        return {"id":check["id"],"status":"error"}
    try:
        mode= int(data["mode"],8)
        limit = int(check["mode"],8)
    except (ValueError, TypeError):
        return {"id":check["id"],"status":"error"}
    if mode & ~limit == 0 and check["owner"] == data["owner"]:
        return {"id":check["id"],"status":"pass"}
    return {"id":check["id"],"status":"fail"}


if __name__ == "__main__":
    snap = load_snapshot("samples/weak.json")
    for check in FILE_CHECKS:
        data = get_file_meta(snap,check["path"])
        res = check_file(data,check)
        assert res["status"] != "pass"