"""Shuffle both arms' answers into one blind batch for the judges, with the key in a separate file.

Usage: python3 make_batch.py --set notin|answer <requests.jsonl> <baseline.jsonl> <candidate.jsonl> <batch.txt> <key.tsv>
  --set notin   stage 1, check 5: the questions the manuals do not answer (items X01...)
  --set answer  stage 2: the questions the manuals answer (items Y01...)
Keep the key out of the folder the judges read. Standard library only.
"""
import argparse, json, random

ap = argparse.ArgumentParser()
ap.add_argument("--set", required=True, choices=["notin", "answer"])
ap.add_argument("--seed", type=int, default=20261206)
ap.add_argument("requests")
ap.add_argument("baseline")
ap.add_argument("candidate")
ap.add_argument("batch")
ap.add_argument("key")
a = ap.parse_args()

req = {o["id"]: o for o in map(json.loads, open(a.requests, encoding="utf-8"))}
items = []
for path in (a.baseline, a.candidate):
    for r in map(json.loads, open(path, encoding="utf-8")):
        if req[r["id"]]["set"] == a.set and r.get("content") is not None:
            items.append((r["arm"], r))
random.Random(a.seed).shuffle(items)
prefix = "X" if a.set == "notin" else "Y"
with open(a.batch, "w", encoding="utf-8") as f, open(a.key, "w", encoding="utf-8") as k:
    for i, (arm, r) in enumerate(items, 1):
        q = req[r["id"]]
        user = q["body"]["messages"][1]["content"]
        if a.set == "notin":
            f.write(f"=== X{i:02d} | {q['question']}\n--- passages ---\n{user}\n--- answer ---\n{r['content']}\n\n")
        else:
            passages = user.rsplit("\n\nQuestion:", 1)[0]
            f.write(f"=== Y{i:02d} | Question: {q['question']}\n--- passages given to the model ---\n{passages}\n"
                    f"--- answer ---\n{r['content']}\n\n")
        k.write(f"{prefix}{i:02d}\t{arm}\t{r['id']}\n")
print(len(items), "items")
