#!/usr/bin/env python3
"""HFE text-only runner — IQ4_XS vs Q4_K_XL, n=6 rollouts, t=0.
Run as root: sudo python3 run_hfe.py [--pilot]
Switches services itself; trap ALWAYS restores strata.service (MAIN)."""
import json, os, subprocess, sys, time, urllib.request, hashlib

HFE_DIR = os.environ.get("HFE_DIR", ".")
HFE = HFE_DIR + "/hfe_public_112.jsonl"
OUT = HFE_DIR + "/run-" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
API = "http://127.0.0.1:5001"
MAXTOK, NROLL, SEED0 = 2048, 6, 2000
PILOT = "--pilot" in sys.argv

def log(m):
    line = time.strftime("%H:%M:%S ") + m
    print(line, flush=True)
    with open(os.path.join(OUT, "run.log"), "a") as f:
        f.write(line + "\n")

def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)

def health():
    try:
        with urllib.request.urlopen(API + "/health", timeout=5) as r:
            return json.load(r)
    except Exception:
        return None

def wait_health(want=None, secs=600):
    t0 = time.time()
    while time.time() - t0 < secs:
        h = health()
        if h and (want is None or want in h.get("model", "")):
            return h
        time.sleep(5)
    raise SystemExit("health timeout, wanted=" + str(want))

def restore_main():
    log("RESTORE: switching back to strata.service (MAIN)")
    sh("systemctl stop strata@unsloth-ud-q4_k_xl 2>/dev/null; systemctl start strata.service")
    h = wait_health("iq4_xs")
    log("MAIN restored: " + json.dumps(h))

def call(model, prompt, seed):
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}],
                       "max_tokens": MAXTOK, "temperature": 0, "seed": seed}).encode()
    req = urllib.request.Request(API + "/v1/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                d = json.load(r)
            c = d["choices"][0]
            msg = c.get("message", {})
            return {"content": msg.get("content") or "",
                    "reasoning_chars": len(msg.get("reasoning_content") or ""),
                    "finish": c.get("finish_reason")}
        except Exception as e:
            log(f"  retry {attempt+1}: {e}")
            time.sleep(10)
    return {"content": "", "reasoning_chars": 0, "finish": "ERROR"}

def run_arm(arm, model_want):
    h = wait_health()
    model = h["model"]
    assert model_want in model, f"wrong model served: {model}"
    log(f"ARM {arm}: model={model}")
    rows = [json.loads(l) for l in open(HFE)]
    txt = [r for r in rows if r["modality"] == "Text-only"]
    if PILOT:
        txt = txt[:4]
    path = os.path.join(OUT, f"raw-{arm}.jsonl")
    done = set()
    if os.path.exists(path):
        for l in open(path):
            d = json.loads(l)
            done.add((d["uuid"], d["rollout"]))
    n = 0
    with open(path, "a") as f:
        for r in txt:
            for i in range(NROLL):
                if (r["uuid"], i) in done:
                    continue
                res = call(model, r["prompt"], SEED0 + i)
                rec = {"arm": arm, "uuid": r["uuid"], "family": r["family_id"],
                       "category": r["category"], "rollout": i, "seed": SEED0 + i,
                       "gold": r["gold_answer"], **res}
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                n += 1
                if n % 10 == 0:
                    log(f"  {arm}: {n} rollouts done")
    log(f"ARM {arm}: complete ({n} new rollouts)")

def main():
    os.makedirs(OUT, exist_ok=True)
    sha = hashlib.sha256(open(HFE, "rb").read()).hexdigest()
    log(f"START pilot={PILOT} dataset_sha256={sha}")
    import atexit
    atexit.register(restore_main)
    # ARM A: main (IQ4_XS) — current service
    run_arm("A-iq4xs", "iq4_xs")
    if PILOT:
        log("PILOT: main arm only, no service switch")
        restore_main()
        log("ALL DONE")
        return
    # ARM B: aux (Q4_K_XL)
    log("SWITCH: stopping MAIN, starting aux strata@unsloth-ud-q4_k_xl")
    sh("systemctl stop strata.service && systemctl start strata@unsloth-ud-q4_k_xl")
    wait_health("q4_k_xl")
    run_arm("B-q4kxl", "q4_k_xl")
    restore_main()
    log("ALL DONE")

main()
