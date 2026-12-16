from attest.logs.kb import search
from attest.registry import REGISTRY
TITLES = {entry["id"]: entry["title"] for entry in REGISTRY}

MAX_LINES = 50
AREAS = {"ssh": ("SSH-",), "accounts": ("ACC-", "FILE-"), "network": ("NET-",),"logging": ("LOG-",), "updates": ("UPD-",)}
INCIDENT_TYPES = ("suspected_compromise", "password_spraying", "brute_force", "user_enumeration", "background")

TOOLS = {
    "get_incident_events": {"incident_id": True, "limit": False},
    "get_config_findings": {"area": True},
    "search_kb": {"incident_type": True},
}

class ToolError(ValueError):
    pass


class Toolbox:
    def __init__(self, incidents, check_results, kb_conn):
        self.incidents = {i["id"]: i for i in incidents}
        self.check_results = check_results
        self.kb = kb_conn

    def get_incident_events(self, incident_id, limit=20):
        if incident_id not in self.incidents:
            raise ToolError(f"unknown incident_id {incident_id!r}")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= MAX_LINES:
            raise ToolError(f"limit must be a whole number from 1 to {MAX_LINES}")

        events = self.incidents[incident_id]["events"]
        return {
            "incident_id": incident_id,
            "total_events": len(events),
            "shown": min(limit, len(events)),
            "lines": [{"line_no": e["line_no"], "time": e["time"], "type": e["type"],
                       "text_untrusted": e["message"]} for e in events[:limit]],
        }

    def get_config_findings(self,area):
        if area not in AREAS:
            raise ToolError(f"area must be one of {sorted(AREAS)}")
        findings=[]
        for i in self.check_results:
            if i["id"].startswith(AREAS[area]):
                findings.append({"id":i["id"],"title":TITLES[i["id"]],"status":i["status"],"reason":i["reason"]})
        return {"area":area,"findings":findings}

    def search_kb(self,incident_type):
        if incident_type not in INCIDENT_TYPES:
            raise ToolError(f"unknown incident_type {incident_type!r}; must be one of {list(INCIDENT_TYPES)}")

        return search(self.kb,incident_type)
    

def call_tool(toolbox,name,args):
    if name not in TOOLS:
        raise ToolError(f"{name} not in {sorted(TOOLS)}")
    if not isinstance(args,dict):
        raise ToolError(f"arguments must be supplied in the form of a dictionary")
    if set(args) - set(TOOLS[name]):
        raise ToolError("Unexpected args")
    for i,r in TOOLS[name].items():
        if r and i not in args:
            raise ToolError(f"Required argument {i} is missing")
    
    return getattr(toolbox,name)(**args)

if __name__ == "__main__":
    import json

    from attest.logs.incidents import group_incidents
    from attest.logs.parse import parse_file
    from attest.logs.rules import classify_all
    from attest.registry import run_all
    from attest.snapshot import load_snapshot

    incidents = classify_all(group_incidents(parse_file("data/logs/OpenSSH_2k.log")))
    box = Toolbox(incidents, [], None)
    print(json.dumps(box.get_incident_events("INC-031", 3), indent=1))
    for bad in [("INC-999", 3), ("INC-031", 0), ("INC-031", True), ("INC-031", "5")]:
        try:
            box.get_incident_events(*bad)
        except ToolError as e:
            print("rejected", bad, "->", e)
    check_results = run_all(load_snapshot("samples/weak.json"))
    
