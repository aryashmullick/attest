
import openpyxl
import re

def load_csa(path):
    f = openpyxl.load_workbook(path,read_only=True)
    sheet = f["Self-Assessment"]
    reqs = {}
    for row in sheet.iter_rows(min_row=1,values_only=True):
        if not row[0] or not re.fullmatch(r"A\.\d+\.\d+ \([a-z]\)",row[0]):
            continue
        req = str(row[0])
        reqs[req] = f"{row[1].replace("\n"," ")}"
    f.close()
    return reqs

if __name__ == "__main__":
    reqs = load_csa("data/reference/cyber-essentials-self-assessment-v202504.xlsx")
    print(reqs)
    print(len(reqs))