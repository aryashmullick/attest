

def recall_at_k(scores,sg_ids,sub_ids,key,k):
    hits=0
    for i in range(len(sg_ids)):
        row = scores[i]
        best = sorted(range(len(sub_ids)), key=lambda j: row[j], reverse=True)[:k]
        top_ids = {sub_ids[j] for j in best}
        if key[sg_ids[i]] & top_ids:
            hits+=1
    return hits / len(sg_ids)
