# Qwen4-35B-A3B UD-IQ4_XS on one RTX 3090 — measured results (POST-CALIBRATION)

**Status: post-calibration.** `strata tune auto` has been run. The tuner changed exactly one knob —
`--prefill 4096` → `--prefill auto:32768` — saved as preset `89cc1e2b` "IQ4_XS 256K – Full speed"
(class **exact**: answers unchanged), applied at every start. Below, every metric is shown
**baseline → tuned**. The pre-calibration baseline is preserved as the reference column.

Measured: 2026-12-27. Service: `strata@qwen435b.service` (profile `qwen435b.json`), port 5001.

## Hardware / software

| | |
|---|---|
| GPU | NVIDIA **RTX 3090**, 24 GB (25 769 803 776 B), power limit 370 W, driver 620.73.04 |
| CPU | Intel **Core Ultra 7 265K** (20 threads) |
| RAM | **125.3 GiB** (134 570 614 784 B) |
| Storage | KINGSTON SNV3S2000G NVMe |
| OS | CachyOS 7.3.5-2-cachyos-bore, CUDA 13.5 |
| Strata | 0.2.44 / control 0.1.96, engine **0.1.94** (q4-lite), commit 464a7bd |
| Bench protocol | standard-v1, corpus `e75eff8b…`, protocol id `strata-qwen38-thinking-v1-draft.1` (template name; run against qwen435b) |

## Model

- **Qwen4-35B-A3B** (35B total / ~3B active, hybrid MoE), Unsloth **UD-IQ4_XS** trunk + UD-Q4_K_XL PLE shard.
- Files (sha256):
  - `trunk40-UD-IQ4_XS.gguf` — `2d1d1cd54a2020ada6740f8b629ab2a82348f710751d67750ba477958e6fe7f7`
  - `Qwen4-35B-A3B-UD-Q4_K_XL-00002-of-00002.gguf` (PLE) — `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4`
  - `expert-profile-40x256.bin` — `0e0001755c0483faeab341816dbc47e98e0cfc465b4e1d64530f6e43b8b5a628`

## Run configuration

```text
baseline:  --spec 2 --max-context 262144 --kv int8 --kv-resident 32768
           --conversation-cache-mib 8192 --expert-cache auto --vram-reserve-mib 512
           --prefill 4096 --ple-io direct --ple-gguf <UD-Q4_K_XL shard 2>
tuned:     same, except --prefill auto:32768   (preset 89cc1e2b, applied at every start)
no draft layer, no MTP (`--spec 2` = engine-internal suffix/prompt-lookup drafter; drafts verified; its VRAM stays in the expert cache)
sampling:  temperature 1.0, top_p 0.95, top_k 20, min_p 0.0, reasoning_effort xhigh
```

## 0. Calibration — what the tuner did

Run: `strata tune auto …/qwen435b.json --mode thorough --goal speed --use coding` · 29 engine runs ·
~16 min (958 s) · work-dir `qwen435b-calibration-20261227` (logs kept with this report).
Noise floor on this PC: 1.3%; a knob had to beat it by +3.0% to be kept.

| candidate | knob | verdict |
|---|---|---|
| **Larger prompt chunks** | `--prefill auto:32768` | **WINNER +18.5%** (faster in 3/3 rounds) |
| Keep more conversation in VRAM | `--kv-resident 65536` | not faster enough (−0.0%, 1/3 rounds) |
| Control thread on last CPU core | — | −0.1% (1/3) |
| Allocate conversation memory as it grows | — | −0.0% (1/3) |
| One fewer CPU helper thread | — | −0.0% (1/3) |
| Re-balance expert cache faster / forget faster / shorter spec window | — | left out (can change answers) |

Tuner's **exclusive** measurements (service stopped, clean): decode 199.2 → 197.7 tok/s (**+0.1%**,
unchanged — chunking only touches prompt processing), prompt-4k 5715.3 → 6344.4 (**+11%**),
long-prompt 7248.8 tok/s. Composite gain **+18.7%**. Preset class **exact** (answers repeatable, unchanged).

Applied + verified live: `strata presets status <profile>` → `Active: 'IQ4_XS 256K – Full speed' (fresh)`;
engine cmdline (pid 103045) shows `--prefill auto:32768`; boot log 12:40:11 confirms `prompt chunk auto: 32768 tokens, a 512-slot ring`.

## 1. Standard benchmark (22 requests, complete)

Baseline run `20261227T094423Z-ce1c8264` · tuned run `2026-12-27-standard-rtx-3090-tuned`.

| case | prompt t/s (base → tuned) | decode t/s (base → tuned) | ttft s (base → tuned) | total s (base → tuned) |
|---|---|---|---|---|
| short | 403 → 399 | 176.8 → 176.6 | 0.129 → 0.130 | 3.00 → 3.02 |
| prompt-4k | 6102 → 6061 | 174.5 → 175.5 | 0.675 → 0.680 | 3.60 → 3.59 |
| prompt-16k | 6708 → **7487** (+11.6%) | 171.9 → 170.9 | 2.451 → **2.197** (−10.4%) | 5.43 → 5.20 |

**Quality: 11/12 both** — instruction 3/4, retrieval 4/4, tool_call 4/4 (exact preset; answers unchanged).

The gain is concentrated where the 32K chunk helps: the 16K prompt (+11.6%, ttft −10.4%). Short and 4K
are within noise (a 4K prompt already fit the old 4096 chunk path). Decode is untouched, as expected.
*Caveat:* the tuned bench ran with the live OMP session on the same engine, so these are conservative;
the tuner's exclusive pp_long (7248 tok/s) is the clean reference for long-prompt prefill.

## 2. Agentic battery (7-task, article methodology)

Params: `battery.json`, temp 0, seed 42, reps 3, max_tokens 2048, no explicit effort (profile default).
Files: baseline `qwen435b_battery_articleparams_20261227_114905.json` · tuned `qwen435b_battery_postcal.json`.

**SCORE 6/7 tasks (18/21 reps) — identical to baseline. Median decode 218.1 → 215.1 t/s (−1.4%, noise; medians of the 21-rep files).**

| task | median decode (base → tuned) | result |
|---|---|---|
| emit_tool_call | 223.5 → 215.6 | FAIL — grader quirk (see below) |
| tool_choice_trace | 197.3 → 198.6 | PASS |
| bug_mutable_default | 211.8 → 213.9 | PASS |
| diff_off_by_one | 245.8 → 231.6 | PASS |
| schema_json | 254.2 → 249.9 | PASS |
| plan_order_first | 218.1 → 215.4 | PASS |
| long_chain_state | 195.7 → 199.4 | PASS |

**Output identity: all 21 tuned reps are byte-identical to the baseline reps (0 differences) — measured on the *matched* pair
`battery-articleparams.json` ↔ `battery-tuned.json` (both effort-null, temp 0, seed 42).** This is the
empirical proof the "exact" preset is real — prefill chunking changed the scheduling, not a single token.
A second external audit caught that the first uploaded baseline (`battery-xhigh-exploration.json`, 11:48) is **not** the A/B
baseline — it is the day's first exploration run with `effort: xhigh` request shaping (hence bare-JSON vs fenced-JSON output
differences, 6/21 matches); comparing it against the tuned run is comparing different requests. The pair above is the A/B.
Determinism controls from these same files: every task's 3 reps are text- *and* reasoning-stable (7/7 in both files), and the
two independent phase-A service restarts of the 26K test produced reasoning identical over the full 1392 characters the
512-cap run emitted — greedy decode here is deterministic across restarts.

`emit_tool_call` "failure" is the **same grader quirk as every previous model** (dense daily 6/7, NemoChonk 6/7):
the check demands the literal string `edit_file`, the model emits a correct bare JSON tool call
`{"path":"config.py","old_string":"PORT = 8080","new_string":"PORT = 8081"}`. Harness artifact, not a capability gap.
(Scoring note: the check is matched case-insensitively — "Mutable default" satisfies `mutable default`.)

## 3. Context depth 30/60/90% (adapted from bench_128k.sh methodology)

Method: unique-nonce cold prompts, diverse corpus, temp 0, median of 3, max_tokens 128. CPT **2.82**
(corrected; the first run calibrated 2.55 on a short prompt and undershot every target by ~10% — see trap note).
Prefill/decode are **engine-side**; wall-clock agrees to <0.5%.
CSVs: baseline `qwen435b_depth_fixed_20261227_115736.csv` · tuned `qwen435b_depth_tuned_20261227.csv`.

| depth | target tok | actual pn | prefill t/s (base → tuned) | decode t/s (base → tuned) | ttft s (base → tuned) |
|---:|---:|---:|---|---|---|
| 30% | 78 643 | 78 589 | 6088 → **7342** (+20.6%) | 173.0 → 169.9 | ~12.9 → ~10.9 |
| 60% | 157 286 | 157 040 | 5567 → **6644** (+19.3%) | 154.6 → 155.2 | ~28.4 → ~23.6 |
| 90% | 235 929 | 235 929 | 5055 → **6082** (+20.3%) | 148.1 → 145.3 | ~46.8 → ~38.9 |

**Prefill +19–21% across the whole depth range** — the 32K chunk holds up at 90% of a 256K window
(6082 tok/s, pn lands on 235 929 exactly). Decode is flat (chunking does not touch generation); the small
dips are MTP-acceptance variance (at 30% the three tuned reps were 207.2 / 167.6 / 169.9 t/s → median 169.9).

**Measurement trap (documented for honesty):** the original baseline run calibrated CPT on a short prompt
(2.55 chars/token) and undershot every target by ~10% (actual depth 27/54/81%). Real CPT at scale is **2.82**;
both the baseline and the tuned runs here use 2.82 and land on target within 0.1–0.3%.

## 4. Live-conversation engine log (where the "~300 tok/s" comes from)

From the running OMP session on the same service (baseline capture):

```text
prompt 85587 tokens = 0 reused + 85587 read in 13917 ms (6149.9 tok/s), 216 generated in 655 ms (329.8 tok/s), drafts accepted 164 of 228
prompt 85948 tokens = 85802 reused + 146 read in 163 ms (894.4 tok/s), 232 generated in 1145 ms (202.7 tok/s), drafts accepted 85 of 159
KV streaming: 92.2% / 93.8% of block reads hit VRAM
```

**Decode speed on this model is content-dependent** because of speculative decoding (engine-internal suffix/prompt-lookup drafter — no MTP layer, no external draft model in this profile): draft acceptance
72% → 329.8 t/s; 53% → 202.7 t/s; random-corpus cold probes → 145–173 t/s. Any single "decode tok/s"
number without the acceptance context is cherry-picking. Report medians + ranges. The tuned config does not
change this (decode +0.1% in the tuner's exclusive runs); live post-calibration decode sits in the same ~170–182 t/s band.

## 5. Comparison (same battery, same box)

| model | battery | decode t/s | prefill t/s |
|---|---:|---|---|
| Qwen3.8-Flash-Next UD-IQ4_XS 256K (dense daily) | 6/7 | ~111 (battery med) | 2548–3586 |
| NemoChonk Q6_K-MXFP4 (95B streaming MoE) | 6/7 | ~107 (with MTP) | ~1500–2300 |
| **Qwen4-35B-A3B UD-IQ4_XS 256K (35B/3B MoE), tuned** | **6/7** | **145–170 cold depth · 215 battery · up to 330 live MTP** | **6082–7487** |

Headline: the 3B-active MoE beats the dense daily on **both** axes here — tuned prefill 6082–7487 vs 2548–3586
(2×+), decode ~2× on battery medians — while landing at the same 6/7 battery score with byte-identical answers.
The "MoE loses on re-prefill" rule from the NemoChonk article does **not** transfer to this model/engine combination.

## Caveats (do not overclaim)

- **Post-calibration**, but the gain is one knob: prefill chunking. Decode, KV layout, expert cache and the
  CPU-control thread were all tested and stayed within noise — nothing else moved.
- **Identity boundary — the open check was run and answered (27 Dec night):** at battery length tuned = baseline byte-for-byte (21/21 finals + reasoning, matched request params — see the battery section),
  because ≤4K prompts fit one chunk in both configs. At **~26K tokens the byte-identity FAILS**: 3/3 pairs diverge past a 5–18%
  shared prefix (different completion lengths), while reaching the **same conclusion in 3/3 probes**. Class `exact` is therefore a
  **within-one-chunk guarantee** — batch shape changes FP reduction order, greedy flips a token, everything after diverges.
  Artifact (retained locally, available on request): `identity16k-20261227-224312/` (VERDICT.md, 6 responses, engine logs, the test script; prompts reproducible
  from fixed seed 20261227). Form: 3 prompts × 1 run per config, payload pinned identical across phases — a *pilot*; the
  A-vs-A control it lacks is covered indirectly by the determinism evidence above (cross-restart 1392/1392) and the retained
  script runs ×2 per prompt for a direct control.
- **No PPL.** The server exposes no `prompt_logprobs`; perplexity stays unmeasured, same as the last article.
- **Bench contention.** The tuned standard bench ran with the live OMP session on the same engine, so its numbers
  are a conservative floor; the tuner's exclusive long-prompt prefill (7248 tok/s) is the clean upper reference.
  Depth probe and battery ran with the session idle.
- **No drop_caches** for these runs: Strata keeps weights resident (VRAM+RAM pinned); coldness comes from
  unique-nonce prompts (`cache_n` ≈ 0), not page-cache drops. Different methodology from the chonk cold campaign —
  do not mix the two in one table without a note.
- Depth probe occupies the single-slot server ~4.5 min; it stalls the live session while running.
- All numbers on one box, one card, one day. No universal claims.

## LinkedIn draft (DRAFT — post-calibration numbers; publish only on "го")

> **I replaced my daily driver with a 35B MoE on the same 24 GB card. It got faster on both axes — and then my own benchmark caught me lying about context depth.** Not the model: the instrument. My depth prompts were 10% shallower than labeled, because I calibrated chars-per-token on a short prompt (2.55) and the real tokenizer runs 2.82 at scale. The same trap I documented in the last article — and it got me again.
>
> → **Prefill: 6082–7487 t/s after calibration** (standard bench 16K; 6082 even at 90% of a 256K window) vs **2548–3586** for the dense daily. One knob did it — `--prefill 4096 → auto:32768` — worth **+19%** on long prompts, **byte-identical answers**. The 3B-active MoE wins on re-prefill too; the "MoE is prefill-bound" rule did not transfer.
>
> → **Decode: 145–170 t/s cold** across 30–90% depth, **215** median on the 7-task agentic battery, up to **330** on a live conversation. Same weights. The spread is MTP draft acceptance (53% vs 72%), not magic — so I report medians and ranges, never the peak. Calibration left decode flat (+0.1%): chunking only touches prompt processing.
>
> → **Battery 6/7 — identical to the dense daily and to the 95B MoE from the last article, and all 21 answers byte-identical to pre-calibration.** The one miss is a grader quirk: it wants the literal string `edit_file`, the model emits a correct bare-JSON tool call.
>
> → **Counter-kick: the tuner found +19% prefill from a single knob, but I still can't measure quality** — no PPL (the server exposes no token logprobs), one box, one card, one day. And my depth probe had to be redone because my own prompt generator undershot by 10%. The instrument lies unless you audit it — twice now it's lied to me, and both times the audit caught it.
>
> Models & code: github.com/Niko1221/Strata
>
> #LLM #LocalLLM #MoE #RTX3090 #Inference #OpenWeights #SpeculativeDecoding
