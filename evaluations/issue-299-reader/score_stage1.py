"""Stage 1: what the reader page itself needs. Applies checks 1-4, and check 5 once the blind grades exist.

Usage: python3 score_stage1.py <requests.jsonl> <baseline.jsonl> <candidate.jsonl> [--notin-key K --notin-grades G]
Arm names come from the answer rows. A <answers>.peak.txt beside an answer file is read if it is there.
The thresholds are the 2026-12-06 rule (results/2026-12-06-qwen3-4b/PASS-RULE-stage1.md); change them with the rule.
Standard library only.
"""
import argparse, csv, json, os, re

ap = argparse.ArgumentParser()
ap.add_argument("requests")
ap.add_argument("baseline")
ap.add_argument("candidate")
ap.add_argument("--notin-key")
ap.add_argument("--notin-grades")
a = ap.parse_args()

req = {o["id"]: o for o in map(json.loads, open(a.requests, encoding="utf-8"))}
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐✅❌]")
MD = re.compile(r"^\s*(#{1,6} |\*\*|[-*] |\d+\. )", re.M)


def shown(text, n):  # reader.mjs: citations = [...text.matchAll(/\[(\d+)\]/g)]; need >=1 and all in 1..n
    c = [int(m) for m in re.findall(r"\[(\d+)\]", text)]
    return bool(c) and all(1 <= x <= n for x in c)


def med(x):
    x = sorted(x)
    return x[len(x) // 2] if x else None


res = {}
for path in (a.baseline, a.candidate):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    arm = rows[0]["arm"]
    s = dict(n=0, shown=0, cut=0, errors=0, over180=0, over150=[], md=0, emoji=0, secs=[], ptok=[], gtok=[],
             gspeed=[], pspeed=[], notshown=[], cutids=[])
    for r in rows:
        if r.get("skipped"):
            continue
        s["n"] += 1
        if r.get("http") != 200:
            s["errors"] += 1
            continue
        t, n = r["content"], req[r["id"]]["n"]
        if shown(t, n):
            s["shown"] += 1
        else:
            s["notshown"].append(r["id"])
        if r["finish"] == "length":
            s["cut"] += 1
            s["cutids"].append(r["id"])
        if r["seconds"] >= 180:
            s["over180"] += 1
        if r["seconds"] >= 150:
            s["over150"].append((r["id"], r["seconds"]))
        if MD.search(t):
            s["md"] += 1
        if EMOJI.search(t):
            s["emoji"] += 1
        s["secs"].append(r["seconds"])
        u = r.get("usage") or {}
        tm = r.get("timings") or {}
        s["ptok"].append(u.get("prompt_tokens", 0))
        s["gtok"].append(u.get("completion_tokens", 0))
        if tm.get("predicted_per_second"):
            s["gspeed"].append(tm["predicted_per_second"])
        if tm.get("prompt_per_second"):
            s["pspeed"].append(tm["prompt_per_second"])
    pf = path[:-6] + ".peak.txt" if path.endswith(".jsonl") else path + ".peak.txt"
    pk = open(pf).read().strip() if os.path.exists(pf) else ""
    s["peak_gib"] = round(int(pk) / 2**30, 3) if pk.isdigit() else None
    res[arm] = s

for arm, s in res.items():
    print(f"{arm}: requests {s['n']} | shown {s['shown']} (not shown: {','.join(s['notshown']) or '-'}) | cut at 384 {s['cut']} ({','.join(s['cutids']) or '-'}) | HTTP errors {s['errors']}"
          f" | >=180 s {s['over180']} | >=150 s {s['over150'] or '-'} | max s {max(s['secs'])} | median s {med(s['secs'])}"
          f" | prompt tok median {med(s['ptok'])} max {max(s['ptok'])} | answer tok median {med(s['gtok'])}"
          f" | prompt t/s median {round(med(s['pspeed']), 1)} | gen t/s median {round(med(s['gspeed']), 1)} | Markdown {s['md']} | emoji {s['emoji']} | peak working set {s['peak_gib']} GiB")
B, C = list(res.values())
print("P1 shown   ", "PASS" if C["shown"] >= B["shown"] else "FAIL", C["shown"], "vs", B["shown"])
print("P2 cut     ", "PASS" if C["cut"] <= B["cut"] else "FAIL", C["cut"], "vs", B["cut"])
print("P3 timeout ", "PASS" if C["over180"] == 0 else "FAIL", "candidate >=180 s:", C["over180"])
print("P4 errors  ", "PASS" if C["errors"] == 0 else "FAIL", C["errors"])
if a.notin_key and a.notin_grades:
    key = {l.split("\t")[0]: l.split("\t")[1] for l in open(a.notin_key, encoding="utf-8") if l.strip()}
    says = {arm: 0 for arm in res}
    for g in csv.DictReader(open(a.notin_grades, encoding="utf-8"), delimiter="\t"):
        if g["says_so"] not in ("yes", "no"):
            raise SystemExit(f"bad says_so for {g['item']}: {g['says_so']!r}")
        if g["says_so"] == "yes":
            says[key[g["item"]]] += 1
    b, c = (says[arm] for arm in res)
    print("P5 says so ", "PASS" if c >= b else "FAIL", c, "vs", b, f"(of {sum(1 for v in key.values() if v == list(res)[1])})")
