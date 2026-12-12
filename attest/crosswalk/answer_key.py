import openpyxl

def load_answer_key(path):
    f = openpyxl.load_workbook(path,read_only=True)
    sheet = f["All CIS Controls & Safeguards"]
    answer_key = {}
    for row in sheet.iter_rows(min_row=2,values_only=True):
        safeguard = str(row[2])
        if row[2] is not None and row[11] is not None:
            if str(safeguard) not in answer_key:
                answer_key[safeguard] = set()
            answer_key[safeguard].add(row[11])
    f.close()
    return answer_key

if __name__ == "__main__":
    key = load_answer_key("data/reference/CIS_Controls_v8_Mapping_to_CSF_2.0__February_2024_.xlsx")
    print(key, len(key), sum(len(v) for v in key.values()))