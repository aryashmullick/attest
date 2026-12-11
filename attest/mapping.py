import yaml
import attest.registry as r
import attest.snapshot as s

def control_status(statuses):
    if not statuses: return "error"
    if "fail" in statuses:
        return "fail"
    if "error" in statuses:
        return "error"
    if all(s == "pass" for s in statuses):
        return "pass"
    return "error"

def control_results(check_results, controls):
    check_results_dict = {x["id"]:x["status"] for x in check_results if x and "id" in x and "status" in x}
    controls_res = {}
    for i in controls:
        res = control_status([check_results_dict.get(x) for x in i["checks"]])
        controls_res[i["id"]] = res
    return controls_res

def requirement_results(control_statuses,requirements):
    req_res = {}
    for i in requirements:
        res = control_status([control_statuses.get(x) for x in i["controls"]])
        req_res[i["id"]] = res
    return req_res

if __name__ == "__main__":
    print(control_status(["pass", "pass", "pass"]))
    print(control_status(["pass", "error", "pass"]))
    print(control_status(["fail", "pass", "pass"]))
    print(control_status(["pass", "fail", "error"]))
    print(control_status([]))
    print(control_status(["pass","abc"]))
    
    with open("data/taxonomy.yaml") as f:
        CONTROLS = yaml.safe_load(f)["controls"]
    with open("data/frameworks/nist_csf_2.yaml") as f:
        REQUIREMENTS_CSF = yaml.safe_load(f)["requirements"]
    for x in ["weak","hardened"]:
        snap = s.load_snapshot(f"samples/{x}.json")
        res = r.run_all(snap)
        cr = control_results(res,CONTROLS)
        print(cr)
        print(requirement_results(cr,REQUIREMENTS_CSF))

