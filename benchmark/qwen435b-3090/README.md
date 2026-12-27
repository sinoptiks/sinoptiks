# Two species of MoE on one RTX 3090 — a two-part measurement report

*A 35B/3B MoE (Qwen4-35B-A3B) doubles my dense daily on both speed axes on the same 24 GB card — and the published rule that said otherwise turns out to have had an unstated premise. All numbers are measurements on one box (RTX 3090, Core Ultra 7 265K, 125 GiB), temp 0, median-of-3, cold prompts; full caveats in each part.*

## Read

| | |
|---|---|
| **[Part 1 — Two species: the rule, the wall, the doubling](PART-1-two-species.md)** | The physics (streaming vs resident MoE), the streaming kind measured on **two engines** (Mistral NemoChonk-Nano 95B: chonk.cpp + Strata, ceiling **2550 t/s**), Qwen4's doubling **at baseline** (6708 vs 2548–3586 prefill, 215 vs ~111 decode), and the depth audit (CPT trap: every probe was 10% shallow; table re-shot). Infographic: `qwen435b-part1-infographic.png`. |
| **[Part 2 — One knob, a byte-identical proof, and the setup I kept](PART-2-tuner-scheme.md)** | The auto-tuner's single knob (`--prefill auto:32768`, **+19%**, class `exact` — 21/21 battery answers byte-identical), why decode is a **range** (145–330 t/s, acceptance-driven), and the two-role production setup: cloud architect (DeepSeek V4.1 Flash 1214, read-only tools) + local builder (Qwen4), **−80–90%** cloud tokens with five checkable reasons. Infographic: `qwen435b-infographic.png`. |

## Headline numbers (one table, for the auditor)

| model / regime | cold prefill t/s | decode t/s | battery |
|---|---:|---:|---:|
| Qwen3.8-Flash-Next 27B dense (daily) | 2548–3586 | ~111 | 6/7 |
| NemoChonk-Nano 95B — **streaming**, chonk.cpp best pack | 1472–2262 | 78 → ~165 (in-model MTP) | 6/7 |
| NemoChonk-Nano 95B — **streaming**, Strata Ultra pinned | **2550** (ceiling) | 52.9 → 128.8 (DMTP5) | — |
| **Qwen4-35B-A3B — resident, baseline** | **6708** (16K bench) · 5055–6088 (depth 90→30%) | **215.4** (median) | 6/7 |
| **Qwen4-35B-A3B — resident, tuned (+11.6–20.6%)** | **6082–7487** | 215.4 (byte-identical answers) | 6/7 |

Decode on the resident MoE is content-dependent (draft acceptance 53→72% ⇒ 203→330 t/s live); the single-number columns are medians, the ranges are in Part 2.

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
└── RESULTS.md                       ← per-run appendix: calibration log, bench JSONs, battery, depth CSVs, sha256
```

## What is and is not certified

- **Certified:** speeds above (engine-side counters + wall-clock agreeing <0.5%), tuned-vs-baseline answer identity (21/21 byte-identical battery reps), tuner methodology (noise floor 1.3%, +3.0% keep-bar, 3/3 rounds), probe landing accuracy (±0.3% of target tokens).
- **Not certified:** quality/recall at 235K tokens (speed measured, needle probes not run); perplexity (server exposes no `prompt_logprobs`); any cross-box generalization (one PC, one card, Dec 2026). The 6/7 battery score has a known grader quirk and cannot resolve small quality deltas.
- **Cross-article caution:** the chonk.cpp cold campaign used `drop_caches`; this campaign does not (weights pinned; cold = unique-nonce prompts). Do not mix the tables.

*Previous article in the series: "Smaller file, slower model: a 95B MoE on a single RTX 3090" — the rule under revision here.*
