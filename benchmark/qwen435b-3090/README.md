# Two species of MoE on one RTX 3090 — a two-part measurement report

*A 35B/3B MoE (Qwen4-35B-A3B) doubles my dense daily on both speed axes on the same 24 GB card — and the published rule that said otherwise turns out to have had an unstated premise. All numbers are measurements on one box (RTX 3090, Core Ultra 7 265K, 125 GiB), one week (22–27 Dec 2026), temp 0, median-of-3, cold prompts; full caveats in each part. This report went through an external audit before publication; the audit's corrections are folded in and marked where they changed a claim.*

## Read

| | |
|---|---|
| **[Part 1 — Two species: the rule, the wall, the doubling](PART-1-two-species.md)** | The physics (streaming vs resident MoE, with the residency evidence being the engine's own startup accounting: all 10 240 experts resident, 16.25 GiB VRAM), the streaming kind measured on **two engines** (Mistral NemoChonk-Nano 95B: chonk.cpp + Strata; observed ceiling **2550–2797 t/s**), Qwen4's doubling **at baseline** (6708 vs 2548–3586 prefill, 218.1 vs ~111 decode), and the depth audit (CPT trap: every probe was 10% shallow; table re-shot). Infographic: `qwen435b-part1-infographic.png`. |
| **[Part 2 — One knob, a byte-identical proof, and the setup I kept](PART-2-tuner-scheme.md)** | The auto-tuner's single knob (`--prefill auto:32768`, **+19%**, class `exact` — 21/21 battery answers byte-identical **on the matched request-params pair**; **the dedicated 26K test then ran: same conclusions 3/3, different bytes — `exact` is a within-one-chunk class**), why decode is a **range** (145–330 t/s; drafter = engine prompt-lookup, acceptance-driven), and the two-role production setup: cloud architect (DeepSeek V4.1 Flash 1214, read-only tools; injection can travel via plans, mitigated Builder-side) + local builder (Qwen4), **−80–90% cloud tokens (billing estimate, not a controlled run)**. Infographic: `qwen435b-infographic.png`. |

## Headline numbers (one table, for the auditor)

| model / regime | cold prefill t/s | decode t/s | battery | measured |
|---|---:|---:|---:|---|
| Qwen3.8-Flash-Next 27B dense (daily) | 2548–3586 | ~111 | 6/7 | 23 Dec, standard bench |
| NemoChonk-Nano 95B — **streaming**, chonk.cpp best pack | 1472–2262 | 78 → ~165 (in-model MTP) | 6/7 | 22–26 Dec, drop_caches |
| NemoChonk-Nano 95B — **streaming**, Strata Ultra pinned | **2550** long-prompt best (2797 at 4K) | 52.9 → 128.8 (DMTP5) | — | 26 Dec |
| **Qwen4-35B-A3B — resident, baseline** | **6708** (16K bench) · 5055–6088 (depth 90→30%) | **218.1** (battery median) | 6/7 | 27 Dec |
| **Qwen4-35B-A3B — resident, tuned (+11.6–20.6%)** | **6082–7487** | 215.1 (battery answers byte-identical, matched params; at 26K pilot: same conclusions, different bytes) | 6/7 | 27 Dec |

Decode on the resident MoE is content-dependent (prompt-lookup draft acceptance 53→72% ⇒ 203→330 t/s live); the single-number columns are medians, the ranges are in Part 2.

## Files

```
benchmark/qwen435b-3090/
├── README.md                        ← this index
├── PART-1-two-species.md            ← part 1 (physics + data + depth audit)
├── PART-2-tuner-scheme.md           ← part 2 (tuner + decode range + two-role scheme)
├── qwen435b-part1-infographic.png   ← part 1 visual (1600×1000)
├── qwen435b-part1-infographic.svg   ← its source
├── qwen435b-infographic.png         ← part 2 visual (1600×1000)
├── qwen435b-infographic.svg         ← its source
├── RESULTS.md                       ← per-run appendix: calibration, bench, battery, depth, sha256
└── raw/                             ← THE A/B BATTERY PAIR: battery-articleparams-baseline.json (218.1 median,
                                       effort-null) ↔ battery-tuned.json (215.1) — plus battery-xhigh-exploration.json
                                       (day's first run, effort xhigh: NOT the A/B baseline; a second audit tripped
                                       on exactly this mispairing, see Part 2 Act I). Depth CSVs (incl. the
                                       trap-evidence first run), calibration logs (tar.gz), NemoChonk Strata-run
                                       master.log, identity16k-20261227-224312/ (26K identity pilot + script:
                                       6 responses, VERDICT.md FAIL, engine logs, exact prompts, run_identity_16k.sh)
```

## What is and is not certified

- **Certified:** speeds above (engine-side counters + wall-clock agreeing <0.5%); tuned-vs-baseline answer identity **at battery length on the matched request-params pair** (21/21 finals *and* 21/21 reasoning streams; the second audit's 6/21 alarm was a mispaired xhigh-effort run — both files ship, pairing documented); the measured **identity boundary** (at ~26K prompts, single-run pilot: byte-divergence past a 5–18% shared prefix, identical conclusions in 3/3 probes — `raw/identity16k-20261227-224312/`); determinism (every battery task stable across 3 reps 7/7 in both files; cross-restart reasoning prefix 1392/1392); tuner methodology (noise floor 1.3%, +3.0% keep-bar, 3/3 rounds); depth-probe landing accuracy (±0.2%, max 0.16%); residency as the engine reports it (full expert-cache coverage in the startup journal).
- **Not certified:** recall/quality at 235K tokens; perplexity (no `prompt_logprobs` on this server); the exact-bus-limit claim (the 2550–2797 ceiling is *observed*, not a bus measurement); the 80–90% cloud-token saving is a billing estimate, not a controlled A/B; any cross-box generalization.
- **Retention note:** the standard-bench raw JSON was not retained (numbers transcribed live); everything else listed in `raw/` is the actual artifact set.
- **Cross-article caution:** the chonk.cpp cold campaign used `drop_caches`; this campaign does not (weights pinned; cold = unique-nonce prompts). Do not mix the tables.

*Previous article in the series: "Smaller file, slower model: a 95B MoE on a single RTX 3090" — the rule under revision here.*
