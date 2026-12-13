import csv
from attest.logs.parse import parse_line, parse_message
EXPECTED = {"failed_password":{"E9","E10","E14"}, "invalid_user": {"E13"}, "accepted":{"E1"},"break_in_attempt":{"E27"},"disconnect":{"E24","E25","E26"},"unparsed":set()}

if __name__ == "__main__":
    with open("data/logs/OpenSSH_2k.log_structured.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    log_d = []
    with open("data/logs/OpenSSH_2k.log","r",encoding='utf-8') as f:
        for line in f.readlines():
            m = parse_line(line)
            event = parse_message(m["message"])
            log_d.append(event)

    all_ids = set().union(*EXPECTED.values())
    agree, wrong = 0,[]
    assert len(log_d) == len(rows)
    for row,event in zip(rows,log_d):
        eID = row["EventId"]
        t = event["type"]
        ok = (eID not in all_ids) if t == "other" else (eID in EXPECTED[t])
        if ok:
            agree+=1
        else:
            wrong.append((row["LineId"],eID,t))
    print(f"{agree}/{len(rows)}")
    print(f"{wrong}")
