import json

import openpyxl
from attest.crosswalk.answer_key import load_answer_key


def load_subcategories(path):
    with open(path,"r",encoding="utf-8") as f:
        data = json.load(f)
        di = data["response"]["elements"]["elements"]
        subs = {}
        withdrawn = []
        for d in di:
            if d.get("text") and d.get("element_type") == "subcategory" and d.get("element_identifier") not in withdrawn:
                subs[d.get("element_identifier")] = d.get("text")
            elif d.get("element_type") == "withdraw_reason":
                sub_id = d.get("element_identifier").removeprefix("WR-")
                if sub_id in subs:
                    del subs[sub_id]
                withdrawn.append(sub_id)
        return subs

def load_safeguards(path,wanted):
    f = openpyxl.load_workbook(path,read_only=True)
    sheet = f["All CIS Controls & Safeguards"]
    safeguards = {}
    for row in sheet.iter_rows(min_row=2,values_only=True):
        safeguard = str(row[2])
        if safeguard not in wanted:
            continue
        safeguards[safeguard] = f"{row[5]} {row[6]}"
    f.close()
    return safeguards

if __name__ == "__main__":
    subs = load_subcategories("data/reference/csf-export.json")
    print(len(subs), "ID.AM-06" in subs, subs["PR.AA-01"][:40])
    key = load_answer_key("data/reference/CIS_Controls_v8_Mapping_to_CSF_2.0__February_2024_.xlsx")
    s = load_safeguards("data/reference/CIS_Controls_v8_Mapping_to_CSF_2.0__February_2024_.xlsx", set(key))
    print(len(s), s["1.1"][:60])