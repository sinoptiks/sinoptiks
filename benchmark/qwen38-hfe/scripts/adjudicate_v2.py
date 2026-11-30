#!/usr/bin/env python3
# adjudicate_v2.py — exploratory recovery score on top of the deterministic auto-score.
# Transparent rules (no model-judge, so no circular grading). It recovers semantically-correct
# answers that the conservative floor rejects for verbosity, but as shown in the audit it is
# IMPRECISE IN BOTH DIRECTIONS — do not treat v2_score as ground truth.
# Input:  $HFE_DIR/final/scores-prog.jsonl   Output: $HFE_DIR/final/adjudicate-v2.jsonl + summary.
import json, re, collections, sys, os

HFE_DIR = os.environ.get("HFE_DIR", ".")
TRANS = str.maketrans({'‘':"'", '’':"'", '“':'"', '”':'"', '–':'-', '—':'-', ' ': ' ', '…':'...'})
STOP = set("a an the is are was were be been being of to in on at for and or but if then than "
           "that this these those it its as by with from into about do does did done have has had "
           "you your we our they their he she his her i me my not no yes can could will would should "
           "may might must so such very just also more most than there here when while which who whom "
           "because since however therefore thus".split())

def norm(s):
    s = str(s).translate(TRANS).lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()

def stem(w):
    if len(w) > 3 and w.endswith("ies"): return w[:-3] + "y"
    if len(w) > 3 and w.endswith("es") and not w.endswith("sses"): return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"): return w[:-1]
    return w

def toks(s):
    return set(stem(w) for w in norm(s).split() if w not in STOP and len(w) > 1)

def nums(s):
    return set(x.replace(",", "") for x in re.findall(r"-?\d[\d,]*\.?\d*", str(s)))

def v2(ans, gold):
    a, g = norm(ans), norm(gold)
    if not a: return 0, "EMPTY"
    if g and len(g) <= 60 and g in a: return 1, "substring"
    gn = nums(gold)
    if gn and gn <= nums(ans): return 1, "numeric"
    gt = toks(gold)
    if not gt: return (1, "empty-gold-toks") if not toks(ans) else (0, "notok")
    at = toks(ans)
    cov = len(gt & at) / len(gt)
    gb = set(" ".join(sorted((x, y))) for x in gt for y in gt if x < y)
    ab = set(" ".join(sorted((x, y))) for x in at for y in at if x < y)
    bcov = (len(gb & ab) / len(gb)) if gb else cov
    score = max(cov, bcov)
    thr = 0.66 if len(gt) >= 5 else 0.75
    return (1, f"content{score:.2f}") if score >= thr else (0, "mismatch")

rows = [json.loads(l) for l in open(os.path.join(HFE_DIR, "final", "scores-prog.jsonl"))]
for r in rows:
    s, m = v2(r.get("content", ""), r.get("gold", ""))
    r["v2_score"], r["v2_method"] = s, m
with open(os.path.join(HFE_DIR, "final", "adjudicate-v2.jsonl"), "w") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")

for arm in ("A-iq4xs", "B-q4kxl"):
    R = [r for r in rows if r["arm"] == arm]
    auto = sum(r["prog_score"] for r in R); v2s = sum(r["v2_score"] for r in R)
    print(f"{arm}: auto={auto}/{len(R)}={100*auto/len(R):.1f}%  v2={v2s}/{len(R)}={100*v2s/len(R):.1f}%  "
          f"recovered={v2s-auto}")

flips = [r for r in rows if r["prog_score"] == 0 and r["v2_score"] == 1]
rev   = [r for r in rows if r["prog_score"] == 1 and r["v2_score"] == 0]
print(f"\nflips auto0->v2_1: {len(flips)} | auto1->v2_0: {len(rev)}")
if "--flip-sample" in sys.argv:
    for r in flips[::max(1, len(flips)//20)][:20]:
        print(f"\n[{r['arm']}] {r['family']} {r['category'][:22]} method={r['v2_method']}")
        print(" GOLD:", repr((r['gold'] or '')[:150]))
        print(" ANS :", repr((r['content'] or '')[:170]))
