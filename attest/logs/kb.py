import sqlite3, yaml, json,datetime
from attest.logs.incidents import group_incidents
from attest.logs.parse import parse_file
from attest.logs.rules import classify_all


def connect(path="data/kb.db",read_only=False):
    if read_only:
        conn = sqlite3.connect(f"file:{path}?mode=ro",uri=True)
        conn.row_factory = sqlite3.Row
        return conn

    conn = sqlite3.connect(path)
    query = """CREATE TABLE IF NOT EXISTS fix_notes (
            id INTEGER PRIMARY KEY,
            incident_type TEXT,
            title TEXT,
            fix TEXT,
            checks TEXT
        )"""
    conn.execute(query)
    query = """CREATE TABLE IF NOT EXISTS incidents (
        id TEXT PRIMARY KEY,
        source TEXT,
        ip TEXT,
        type TEXT,
        severity TEXT,
        reason TEXT,
        start TEXT,
        end TEXT,
        failures INTEGER,
        diagnosis TEXT,
        saved_at TEXT
        )"""
    conn.execute(query)
    conn.row_factory = sqlite3.Row
    return conn

def load_fix_notes(conn: sqlite3.Connection, seed_path="data/kb_seed.yaml"):
    with open(seed_path,"r",encoding="utf-8") as f:
        seed = yaml.safe_load(f)["notes"]
    with conn:
        query = """DELETE FROM fix_notes"""
        conn.execute(query)
        query = """INSERT INTO fix_notes (incident_type, title, fix, checks) VALUES (?,?,?,?)"""
        for e in seed:
            conn.execute(query,(e["incident_type"],e["title"],e["fix"],json.dumps(e["checks"])))
    return len(seed)

def search(conn: sqlite3.Connection,incident_type):
    search_res = []
    incident_res = []
    query = """SELECT * FROM fix_notes WHERE incident_type = ? ORDER BY id"""
    res = conn.execute(query,(incident_type,))
    for i in res:
        search_res.append({"title":i["title"],"fix":i["fix"],"checks":json.loads(i["checks"])})
    query = """SELECT * FROM incidents WHERE type = ? AND diagnosis IS NOT NULL ORDER BY saved_at DESC LIMIT 3"""
    res = conn.execute(query,(incident_type,))
    for i in res:
        incident_res.append({"id":i["id"],"ip":i["ip"],"failures":i["failures"],"reason":i["reason"], "diagnosis":json.loads(i["diagnosis"])})
    return {"fix_notes":search_res,"past_incidents":incident_res}

def save_incident(conn: sqlite3.Connection, incident:dict, source, diagnosis=None):
    with conn:
        query = """INSERT OR REPLACE INTO incidents 
        (id, source, ip, type, severity, reason, start, end, failures, diagnosis, saved_at) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        params = (f"{source}:{incident["id"]}",source,incident["ip"],incident["type"],incident["severity"],
                  incident["reason"],incident["start"].isoformat(),incident["end"].isoformat(),incident["failures"],
                  json.dumps(diagnosis) if diagnosis is not None else None,datetime.datetime.now().isoformat(timespec="seconds"))
        conn.execute(query,params)
    

if __name__ == "__main__":
    conn = connect()
    print(load_fix_notes(conn))

    conn.close()
