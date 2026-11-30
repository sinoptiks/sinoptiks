#!/usr/bin/env python3
"""HFE scorer. Stage 1 (prog): deterministic scoring + audit list.
Stage 2 (final): metrics from adjudicated.csv (human_score column filled).
Metrics follow the HFE tech report (n=6, k=4): pass@1, pass@4, pass^4,
family pass@4, family pass^4, Family Reliability Gap."""
import json, csv, sys, os, re, math, difflib
from collections import defaultdict

HFE_DIR = os.environ.get("HFE_DIR", ".")
RUN = sys.argv[1] if len(sys.argv) > 1 else None
STAGE = sys.argv[2] if len(sys.argv) > 2 else "prog"
if not RUN:
    RUN = sorted(d for d in os.listdir(HFE_DIR) if d.startswith("run-"))[-1]
D = f"{HFE_DIR}/{RUN}"

TRANS = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"',
                       "–": "-", "—": "-", " ": " ", "…": "..."})

def norm(s):
    s = str(s).translate(TRANS).lower().strip()
    s = re.sub(r"[*_`#]", "", s)
    s = re.sub(r"\ba(n)?\b", "", s)
    s = re.sub(r"[.,!?:\"'()]+$|^[:,]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def num(s):
    try:
        return float(str(s).replace(",", "").replace("$", "").strip())
    except Exception:
        return None

def items(s):
    parts = re.split(r"[;,]\s*|\n+", str(s))
    return sorted(norm(p) for p in parts if norm(p))

def gold_core(g):
    g = str(g).strip()
    m = re.match(r"^(.*?[.!?])\s+\S", g)
    if m and len(m.group(1)) <= 80:
        return m.group(1)
    return g

NEG = re.compile(r"\b(not|never|no|incorrect|wrong|cannot|disagree)\b")

def score_one(ans, gold):
    a, g = norm(ans), norm(gold)
    if not a:
        return 0, "EMPTY"
    if a == g:
        return 1, "exact"
    na, ng = num(ans), num(gold)
    if na is not None and ng is not None and abs(na - ng) < 1e-9:
        return 1, "numeric"
    ia, ig = items(ans), items(gold)
    if len(ig) > 1 and ia == ig:
        return 1, "set"
    gc = norm(gold_core(gold))
    if gc and gc in a and not NEG.search(a[:a.find(gc) + 40]):
        return 1, "containment"
    first = norm(ans.split("\n")[0])
    if gc and difflib.SequenceMatcher(None, gc, first).ratio() >= 0.85 \
            and not NEG.search(first):
        return 1, "fuzzy"
    if gc and a in gc and len(a) > 2:
        return 0, "partial"
    return 0, "mismatch"

def load_raw():
    recs = []
    for arm in ("A-iq4xs", "B-q4kxl"):
        p = f"{D}/raw-{arm}.jsonl"
        try:
            for l in open(p):
                recs.append(json.loads(l))
        except FileNotFoundError:
            pass
    return recs

def prog_stage():
    recs = load_raw()
    audit = []
    with open(f"{D}/scores-prog.jsonl", "w") as f:
        for r in recs:
            s, m = score_one(r["content"], r["gold"])
            r["prog_score"], r["prog_method"] = s, m
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            if m in ("containment", "partial", "mismatch", "EMPTY") or s == 0:
                audit.append(r)
    with open(f"{D}/adjudicate.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["uuid", "arm", "rollout", "prog_score", "prog_method", "gold", "answer", "human_score"])
        for r in audit:
            w.writerow([r["uuid"], r["arm"], r["rollout"], r["prog_score"], r["prog_method"],
                        str(r["gold"])[:200], (r["content"] or "")[:300], ""])
    print(f"scored {len(recs)} rollouts, audit list: {len(audit)} rows -> adjudicate.csv")

def metrics(scores):
    # scores: {(arm,uuid): [c of 6 correct]}
    by_arm = defaultdict(dict)
    fams = defaultdict(lambda: defaultdict(list))
    for (arm, uuid), c in scores.items():
        by_arm[arm][uuid] = c
    C = math.comb
    out = {}
    for arm, per_uuid in by_arm.items():
        n = 6
        p1 = sum(c / n for c in per_uuid.values()) / len(per_uuid)
        p4 = sum(1 - C(n - c, 4) / C(n, 4) for c in per_uuid.values()) / len(per_uuid)
        pp4 = sum(C(c, 4) / C(n, 4) for c in per_uuid.values()) / len(per_uuid)
        fam = defaultdict(list)
        for r in load_raw():
            if r["arm"] == arm:
                fam[r["family"]].append(r["uuid"])
        fp4, fpp4 = [], []
        for _fam, uuids in fam.items():
            v1 = 1.0
            v2 = 1.0
            for u in set(uuids):
                c = per_uuid[u]
                v1 *= C(n - c, 4) / C(n, 4)
                v2 *= C(c, 4) / C(n, 4)
            fp4.append(1 - v1)
            fpp4.append(v2)
        out[arm] = {"prompts": len(per_uuid), "families": len(fam),
                    "pass@1": round(p1 * 100, 1), "pass@4": round(p4 * 100, 1),
                    "pass^4": round(pp4 * 100, 1),
                    "family_pass@4": round(sum(fp4) / len(fp4) * 100, 1),
                    "family_pass^4": round(sum(fpp4) / len(fpp4) * 100, 1)}
        out[arm]["gap_pp"] = round(out[arm]["family_pass@4"] - out[arm]["family_pass^4"], 1)
    return out

def final_stage():
    human = {}
    with open(f"{D}/adjudicated.csv") as f:
        for row in csv.DictReader(f):
            if row["human_score"].strip() != "":
                human[(row["arm"], row["uuid"], int(row["rollout"]))] = int(row["human_score"])
    scores = defaultdict(int)
    seen = defaultdict(int)
    for r in load_raw():
        key = (r["arm"], r["uuid"], r["rollout"])
        s = human.get(key, r.get("prog_score", score_one(r["content"], r["gold"])[0]))
        seen[(r["arm"], r["uuid"])] += 1
        scores[(r["arm"], r["uuid"])] += s
    for k, tot in seen.items():
        assert tot == 6, f"{k}: {tot} rollouts, expected 6"
    m = metrics(scores)
    print(json.dumps(m, indent=1))
    with open(f"{D}/metrics.json", "w") as f:
        json.dump(m, f, indent=1)

if STAGE == "prog":
    prog_stage()
else:
    final_stage()
