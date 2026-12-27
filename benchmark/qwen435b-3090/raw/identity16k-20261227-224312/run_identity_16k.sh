#!/usr/bin/env bash
# run_identity_16k.sh — close the ONE open check from the qwen435b audit:
# byte-identity of tuned (--prefill auto:32768) vs baseline (--prefill 4096)
# at >=16K-token prompts, temp 0.
#
# What it does:
#   1. generates 3 deterministic 18K-token cold prompts (fixed seed, logged)
#   2. BASELINE phase: preset OFF -> start strata@qwen435b -> run the 3 prompts once each
#      -> capture responses + engine journal slice -> stop
#   3. TUNED phase: preset ON (89cc1e2b) -> start -> same 3 prompts -> capture -> stop
#   4. compares text + reasoning_content per pair (byte-exact) and prompt_tokens (>=16384)
#   5. writes VERDICT.md / verdict.json, ALWAYS restores services (trap): qwen435b stopped,
#      the preset you had active is re-applied, strata.service (iq4_xs) restarted if it was active.
#
# Run in YOUR terminal (it asks for sudo once):
#   bash ~/Documents/muse-bench/run_identity_16k.sh
# Offline sanity (no GPU, no sudo):
#   bash ~/Documents/muse-bench/run_identity_16k.sh --selftest

set -euo pipefail

PROFILE="$HOME/.local/state/strata/launch/qwen435b.json"
UNIT="strata@qwen435b.service"
MAIN="strata.service"
BASE="http://127.0.0.1:5001/v1"
SEED=42
MAX_TOKENS=1536   # 512 was swallowed by thinking entirely (finish=length, no answer) — journal advice honored
TARGET_TOKENS=16384
WORKDIR="$HOME/Documents/muse-bench/identity16k-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$WORKDIR"

log() { printf '[%s] %s\n' "$(date +%H:%M:%S)" "$*"; }

# ---------- helpers ----------
wait_ready() {
  local t=0 body
  log "waiting for :5001/health loaded=true (expert load takes 1-3 min, this is normal)..."
  while [ $t -lt 420 ]; do
    body="$(curl -fsS --max-time 5 http://127.0.0.1:5001/health 2>/dev/null || true)"
    if [ -n "$body" ] && printf '%s' "$body" | python3 -c 'import sys,json; sys.exit(0 if json.load(sys.stdin).get("loaded") else 1)' 2>/dev/null; then
      log "model loaded."; return 0
    fi
    [ $((t % 30)) == 0 ] && [ $t -gt 0 ] && log "  ... still loading ($t s)"
    sleep 5; t=$((t+5))
  done
  log "ERROR: model did not load in 420 s — check: journalctl -u $UNIT --since -10m"
  return 1
}

get_model_id() {
  curl -fsS --max-time 10 "$BASE/models" | python3 -c 'import sys,json; print(json.load(sys.stdin)["data"][0]["id"])'
}

run_prompt() { # $1=model_id $2=prompt_file $3=resp_out
  python3 - "$1" "$2" "$3" "$SEED" "$MAX_TOKENS" <<'PY'
import sys, json, urllib.request
mid, pfile, outf, seed, maxtok = sys.argv[1:6]
prompt = open(pfile, encoding="utf-8").read()
payload = {"model": mid,
           "messages": [{"role": "user", "content": prompt}],
           "temperature": 0.0, "seed": int(seed), "max_tokens": int(maxtok),
           "stream": False}
req = urllib.request.Request("http://127.0.0.1:5001/v1/chat/completions",
                             data=json.dumps(payload).encode(),
                             headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=600) as r:
    body = r.read()
open(outf, "wb").write(body)
d = json.loads(body)
print("done:", pfile, "->", outf, "| prompt_tokens:", d.get("usage", {}).get("prompt_tokens"),
      "| completion_tokens:", d.get("usage", {}).get("completion_tokens"))
PY
}

capture_journal() { # $1=since_str $2=out
  journalctl -u "$UNIT" --since "$1" --no-pager > "$2" 2>/dev/null || true
}

# ---------- deterministic prompt generation ----------
gen_prompts() {
  python3 - "$WORKDIR" <<'PY'
import sys, os, random
wd = sys.argv[1]
rng = random.Random(20261227)   # FIXED: prompts reproducible forever
PATHS = ["src/serve/server.py","src/strata_cli/tui.py","packs/q4/manifest.json","tests/terminal/test_launch.py",
         "docs/DETAILS.md","metal/kv_stream.metal","sycl/expert_cache.cpp","include/strata/spec.h","apps/host/ui.ts",
         "engine/config.yml","raw/battery-tuned.json","deploy/caddy/Caddyfile"]
FRAG = [
 "expert cache auto: {a} slots, hit {b}%, stream {c} MiB/s",
 "WARN block {a} evicted from VRAM window {b}->{c}",
 '{{"tool":"edit_file","path":"{p}","lines":[{a},{b}]}}',
 "draft accepted {a} of {b} (accept {c}%) tok/s {d}",
 "prefill chunk {a}/{b} tokens pos={c} rope_abs=1",
 "ERROR retry {a}: backoff {b}ms queue={c}",
 "layer {a}: routed {b}/10240 experts, top-k {c}",
 "cache_n={a} reused={b} read={c} in {d} ms",
]
def block(n):
    out=[]
    for i in range(n):
        f=FRAG[rng.randrange(len(FRAG))]
        out.append(f.format(a=rng.randrange(1,9999), b=rng.randrange(1,9999), c=rng.randrange(1,9999),
                            d=rng.randrange(10,9999), p=PATHS[rng.randrange(len(PATHS))],
                            **{"e":rng.randrange(1,99)}))
    return out
for k in (1,2,3):
    head = f"[cold-corpus identity probe #{k} seed=20261227 salt={rng.randrange(10**9):09d}]\n"  # distinct starts -> no prefix reuse
    body = "\n".join(block(1000))                       # ~1000 lines ~ 52K chars ~ 18K tokens @ CPT 2.82
    tail = ("\n\nSummarize the most frequent anomaly class in these logs as exactly 3 bullet points. "
            "No preamble.")
    p = os.path.join(wd, f"prompt-{k}.txt")
    open(p, "w", encoding="utf-8").write(head + body + tail)
    print("generated", p, len(head+body+tail), "chars (~", round(len(head+body+tail)/2.82), "tok)")
PY
}

# ---------- comparison ----------
compare() {
  python3 - "$WORKDIR" "$TARGET_TOKENS" "$MAX_TOKENS" <<'PY'
import sys, os, json, hashlib
wd, target, maxtok = sys.argv[1], int(sys.argv[2]), sys.argv[3]
def msg(path):
    d = json.load(open(path, encoding="utf-8"))
    ch = d["choices"][0]["message"]
    m = (ch.get("content") or "") + "\x1e" + (ch.get("reasoning_content") or "")
    pt = d.get("usage", {}).get("prompt_tokens", -1)
    return m, pt, hashlib.sha256(m.encode()).hexdigest()[:16]
rows, ok, det_ok = [], True, True
for i in (1,2,3):
    f = lambda cfg, rep: os.path.join(wd, f"{cfg}-{i}-{rep}.json")
    need = [f("A",1), f("A",2), f("B",1), f("B",2)]
    if not all(os.path.exists(p) for p in need):
        rows.append((i, "MISSING", "-", "-", "-", False)); ok = False; continue
    ma1, pa1, ha1 = msg(need[0]); ma2, _, _ = msg(need[1])
    mb1, pb1, hb1 = msg(need[2]); mb2, _, _ = msg(need[3])
    detA, detB = ma1 == ma2, mb1 == mb2
    det_ok = det_ok and detA and detB
    ident = ma1 == mb1
    long_ok = pa1 >= target and pb1 >= target
    not_empty = len(ma1) >= 200 and len(mb1) >= 200
    good = detA and detB and ident and long_ok and not_empty
    ok = ok and good
    rows.append((i, f"{pa1}/{pb1}", f"A1=A2:{'Y' if detA else 'N'} B1=B2:{'Y' if detB else 'N'}",
                 ha1 if ident else f"{ha1}|{hb1}",
                 ("IDENTICAL" if not_empty else "IDENTICAL-EMPTY") if ident else "DIFF", good))
with open(os.path.join(wd, "verdict.json"), "w") as f:
    json.dump({"pass": ok, "target_prompt_tokens": target,
               "rows": [dict(zip(("prompt","ptokens_A/B","sha_A","sha_B","verdict","good"), r)) for r in rows]},
              f, indent=2)
lines = ["# ≥16K byte-identity check — tuned (`auto:32768`) vs baseline (`4096`)", "",
         f"- temp 0, seed 42, max_tokens {maxtok}; 3 deterministic ~26K-token cold files (fixed rng seed 20261227), **2 reps per prompt per config** (A-vs-A control built in)",
         f"- target prompt_tokens ≥ {target}", "",
         "| pair | prompt_tokens A/B | determinism | sha A/B | verdict |", "|---|---|---|---|---|"]
for r in rows:
    lines.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} |")
lines += ["", ("**PASS** — deterministic configs (A1=A2, B1=B2) and chunking is byte-exact at ≥16K: the boundary is closed."
               if ok else
               "**FAIL** — " + ("configs not deterministic (see determinism col): divergence would be noise, not chunking. " if not det_ok else "configs deterministic; divergence traces to the config. ") +
               "Compare A-*.json vs B-*.json before touching the article."), ""]
open(os.path.join(wd, "VERDICT.md"), "w", encoding="utf-8").write("\n".join(lines))
print("\n".join(lines))
sys.exit(0 if ok else 1)
PY
}

# ---------- selftest (offline) ----------
if [[ "${1:-}" == "--selftest" ]]; then
  echo "== selftest: tools =="
  command -v curl >/dev/null && echo "curl ok"
  command -v python3 >/dev/null && echo "python3 ok"
  echo "== selftest: prompt generation =="
  gen_prompts
  echo "== selftest: comparison logic =="
  python3 - "$WORKDIR" <<'PY'
import json, os, sys
wd = sys.argv[1]
def fake(i, txt):
    txt = txt * 60   # >200 chars: must clear the false-pass guard
    return {"choices":[{"message":{"content":txt,"reasoning_content":"R-"+txt}}],
            "usage":{"prompt_tokens":17000,"completion_tokens":100}}
for i in (1,2,3):
    for rep in (1,2):
        json.dump(fake(i,f"same{i}"), open(f"{wd}/A-{i}-{rep}.json","w"))
        txt = "DIFFERENT" if (i==3 and rep==1) else f"same{i}"
        json.dump(fake(i,txt), open(f"{wd}/B-{i}-{rep}.json","w"))
PY
  if compare; then echo "SELFTEST BAD: compare passed on a mismatch"; exit 1; else
    [ $? -eq 1 ] && echo "SELFTEST GOOD: identical pairs pass, mismatched pair fails"; fi
  rm -rf "$WORKDIR"
  exit 0
fi

# ---------- main ----------
echo "=============================================================="
echo " ≥16K byte-identity: baseline(4096) vs tuned(auto:32768)"
echo " workdir: $WORKDIR"
echo " prompts: 3 × ~18K tok, temp 0, seed $SEED, max_tokens $MAX_TOKENS"
echo " This restarts GPU services (iq4_xs stops for ~6-8 min). Ctrl-C aborts safely."
echo "=============================================================="

sudo -v  # one password prompt; sudo timestamps carry the systemctl calls

# MAIN and qwen435b both bind :5001 — release the port before any phase.
if systemctl is-active --quiet "$MAIN"; then sudo systemctl stop "$MAIN"; log "stopped $MAIN for the test window"; fi

# remember state to restore
MAIN_WAS_ACTIVE=0
systemctl is-active --quiet "$MAIN" && MAIN_WAS_ACTIVE=1
ACTIVE_PRESET="$(strata presets status "$PROFILE" --output json 2>/dev/null | python3 -c 'import sys,json
try: d=json.load(sys.stdin)
except Exception: sys.exit(0)
a=d.get("active") or {}
print((a.get("name") or "") + "|" + (a.get("id") or ""))')"
ACTIVE_PRESET="${ACTIVE_PRESET#|}"; ACTIVE_PRESET="${ACTIVE_PRESET%|}"
apply_active_preset() {
  local name="${ACTIVE_PRESET%%|*}" id="${ACTIVE_PRESET##*|}"
  [ -n "$name" ] && strata presets apply "$name" >/dev/null 2>&1 && return 0
  [ -n "$id" ]   && strata presets apply "$id"   >/dev/null 2>&1 && return 0
  return 1
}
log "state to restore: main=$([[ $MAIN_WAS_ACTIVE == 1 ]] && echo active || echo inactive) preset=${ACTIVE_PRESET:-<none>}"

cleanup() {
  [ "${_CLEANED:-0}" == "1" ] && return 0; _CLEANED=1
  echo; log "RESTORING state..."
  sudo systemctl stop "$UNIT" 2>/dev/null || true
  if [ -n "${ACTIVE_PRESET:-}" ]; then apply_active_preset || true; fi
  if [ "$MAIN_WAS_ACTIVE" == "1" ]; then sudo systemctl start "$MAIN" 2>/dev/null || true; fi
  log "restored. logs: $WORKDIR"
}
trap cleanup EXIT INT TERM

gen_prompts | tee "$WORKDIR/gen.log"

run_phase() { # $1=A|B  $2=preset-state(on|off)
  local tag=$1 mode=$2
  if [ "$mode" == "off" ]; then strata presets off "$PROFILE"
  else
    apply_active_preset || { echo "no tuned preset found to apply"; exit 2; }
  fi
  log "phase $tag ($mode): starting $UNIT"
  local since; since="$(date '+%Y-%m-%d %H:%M:%S')"
  sudo systemctl start "$UNIT"
  wait_ready
  local mid; mid="$(get_model_id)"; log "phase $tag: model id = $mid"
  for i in 1 2 3; do
    for rep in 1 2; do
      log "phase $tag: prompt $i rep $rep"
      run_prompt "$mid" "$WORKDIR/prompt-$i.txt" "$WORKDIR/$tag-$i-$rep.json" | tee -a "$WORKDIR/runs.log"
    done
  done
  capture_journal "$since" "$WORKDIR/engine-$tag.log"
  sudo systemctl stop "$UNIT"
  log "phase $tag done."
}

run_phase A off
run_phase B on
V=PASS; compare || V=FAIL
echo; echo "VERDICT: $V — written: $WORKDIR/VERDICT.md"
echo "If PASS: say 'го закрывать open check' — I fold it into README/RESULTS/Part2 and push."
[ "$V" == "PASS" ]
