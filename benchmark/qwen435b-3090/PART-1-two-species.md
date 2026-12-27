# Part 1 — Two species of MoE on one RTX 3090: the rule I published, and the wall its hidden premise built

*Follow-up to "Smaller file, slower model". Last month I wrote that an agent on one card should stay on its dense daily, because MoE loses on re-prefill. This month a 35B MoE ran the same harness on the same card and beat it on both axes. Nothing was wrong with my law; something was wrong with how I stated it. This part covers the physics and the data: the streaming species measured on two engines, the resident species measured across a 256K window — and the instrument trap that made me re-shoot every depth number. The mechanism — the auto-tuner's single knob, the byte-identical proof, the decode range, and the two-role setup I actually keep — is [Part 2](PART-2-tuner-scheme.md).*

![Two species of MoE on one RTX 3090 — the streaming wall, the resident doubling, and the depth audit](qwen435b-part1-infographic.png)

## The sentence I published, and the model that came for it

Here is my own paragraph, from the previous article, verbatim:

> **Agentic work / frequent long re-prefill → stay on the dense daily model.** An agent that re-reads big contexts constantly is prefill-bound, and there, a dense model on one card beats any "95B for the same price."

It was true. Every number behind it was measured cold, median of three, on my 3090. What I did not write down is the premise the paragraph was silently about: **it was only ever about a streaming MoE** — one whose experts do not fit and pay a PCIe trip per routed token. In my head the rule had quietly graduated from *"this regime loses"* to *"MoE loses"*.

**Qwen4-35B-A3B** came for it. 35B total, ~3B active, MoE — same card, same harness, same 7-task agentic battery, 256K window. Prefill, *before any tuning*: **6708 tok/s** at the standard 16K bench vs the dense daily's 2548–3586 (same 22-request protocol, `standard-v1`, run 23 Dec). Decode, battery median: **218.1 vs ~111**. Both axes. The rule did not transfer — and the reason it did not is the best argument I have found this month for stating a law with its boundary in the sentence.

Note what that paragraph no longer needs: the +19% tuning knob from Part 2. The doubling is there at baseline. The tuner made it bigger; it did not make it true.

## What ran

| | |
|---|---|
| GPU | NVIDIA **RTX 3090**, 24 GB, power limit 370 W, driver 620.73.04 |
| CPU / RAM | Intel **Core Ultra 7 265K** (20 threads) / **125 GiB** DDR5 |
| OS | CachyOS, CUDA 13.5 |
| Engine | **Strata** 0.2.44 — control 0.1.96, engine 0.1.94 (q4-lite backend) |
| Model | **Qwen4-35B-A3B**, Unsloth **UD-IQ4_XS** quant pack (trunk `trunk40` 19.9 GB + **PLE** shard UD-Q4_K_XL 11.5 GB), 256K window |

Run configuration (baseline; Part 2's tuned run differs only in the prefill chunk): `--spec 2 --max-context 262144 --kv int8 --kv-resident 32768 --expert-cache auto --prefill 4096 --ple-io direct --ple-gguf <UD-Q4_K_XL shard 2>`, vision off. `--spec 2` is required by the native IQ pack; speculation runs **in-model** (Part 2, Act II). Sampling is the model card's thinking preset (temp 1.0 / top_p 0.95 / top_k 20) — the server injects it from its built-in model-card table, which I audited against the card rather than trusting.

**Methodology — the boring guarantee.** Standard bench: 22 requests, versioned protocol and corpus. Battery: 7 agentic tasks, temp 0, seed 42, 3 reps, keyword-graded. Depth probes: unique-nonce cold prompts (verified `cache_n ≈ 0`), temp 0, median of 3, engine-side prefill/decode counters with wall-clock agreeing <0.5%. One deliberate difference from the chonk.cpp campaign: **no `drop_caches`** — Strata pins weights resident (VRAM+RAM), so coldness here means *uncached prompts*, not dropped page cache. Do not mix these two articles' tables with the chonk cold-campaign numbers without this note.

## Act I — the two species of MoE on 24 GB

Last month's law was: **speed = what is resident in VRAM**. It explained four quants of a 95B streaming MoE, where every "smaller file" bet lost because the savings came out of the expert cache.

Qwen4-35B-A3B tests the other side of that law — the regime the law was always implicitly about. And residency here is a **log line, not an arithmetic guess** (this distinction survived the external audit; my first draft inferred residency from pack sizes, which was the wrong reasoning — the pack files total ~31 GB and would indeed not fit). What the service journal prints on every successful start:

```text
[strata] loading the experts into RAM (about 20 GB) and locking part of them for the GPU.
[strata] experts loaded: 16.25 GiB at 19.83 GiB/s (4 s so far)
[strata] filling the GPU's expert cache (10240 experts, 16.25 GiB of VRAM) ...
```

`10 240 experts, 16.25 GiB` is **full coverage: every expert of the model is resident in VRAM**, with the dense trunk and the int8 KV (the engine's own accounting: `~789 MiB` for the session at 262 144 tokens) fitting under the 24 GB budget. Part of how it fits: this profile loads **no draft layer** — the ~1 GiB it would take stays in the expert cache (Part 2, Act II). The KV-streaming subsystem separately reports `92.2% / 93.8% of block reads hit VRAM` for KV blocks beyond the resident window — that figure is about KV, not experts; my first draft conflated the two. Different species from the 95B, whose cache covered only a slice of its experts and whose tokens paid the bus.

And once residency holds, the arithmetic flips:

- A **streaming** MoE's prefill is byte-traffic: you pay for experts crossing the bus, and the prefill-vs-length curve is flat because bytes-per-token don't care how far apart positions are. Compute capacity is irrelevant; you are a network card.
- A **resident** MoE's prefill is compute again — and compute scales with **active** parameters. With ~3B active per token, a 35B MoE computes *less* than my dense 27B daily per token, at the same byte traffic that no longer exists.

| | prefill t/s | decode (battery median) | battery |
|---|---:|---:|---:|
| Qwen3.8-Flash-Next UD-IQ4_XS 256K (dense daily) | 2548–3586 | ~111 | 6/7 |
| NemoChonk Q6_K-MXFP4 95B (**streaming** MoE) | ~1500–2300 | ~107 | 6/7 |
| **Qwen4-35B-A3B UD-IQ4_XS 256K (resident MoE, baseline)** | **6708** (16K bench) | **218.1** | **6/7** |

Same battery, same grader, same box. Rows 1–2 are from the previous campaign (22–26 Dec; the chonk rows with `drop_caches`), row 3 from 27 Dec — one PC, one card, one week. The 3B-active MoE beats the dense daily by **~1.9–2.6× on prefill and ~2.0× on decode** at baseline — including the re-prefill axis where my published paragraph said it would lose.

**The law survived; my sentence didn't.** Residency decides the regime. The regime decides the arithmetic. A rule published without its boundary condition is a guess with citations.

## Act II — the streaming kind, in data: Mistral's Nano ran on both engines

The 95B in that table is **NemoChonk-Nano-95B-A7B** — Mistral's *Mistral 5 Nano* preview (95B total / ~7B active, Gated-DeltaNet hybrid). I ran it twice on this card: through chonk.cpp (the previous article's campaign) and through Strata. Same box, cold, temp 0, median-of-3 throughout:

| engine / build | pack | cold prefill t/s | decode t/s | notes |
|---|---|---:|---:|---|
| **chonk.cpp** Q6_K-MXFP4 ★ | 52.2 GB GGUF | 2262 / 2190 / 2158 (30/60/90% of 128K) | 78 base → **~165** in-model MTP | speed tracked MoE-cache residency (10.4 GB), not file size |
| **chonk.cpp** Q8_0-MXFP4 | 53.4 GB GGUF | 2237 (60% of 128K) | 75 base → ~153 | better quality (lowest KLD), no speed free |
| **chonk.cpp** UD-Q3_K_XL | 49.9 GB GGUF | 1472 (−35%) | ~80 | smaller file, slower model — the format loss |
| **Strata** Ultra pack (KV q8 + DMTP5 draft) | 49 GB `.strata` | **2550** (pp_cold 2737, pp4k 2797) | **128.8** median (127.6–136.4 across 5 runs) | VRAM peak 23 908 / 24 576 MiB — pinned to the teeth; RSS 45.3 GB |
| Strata, earlier 128K profile | 47 GB `.strata` | — | 52.9 | external club-3090 receipt #2325 — pre-DMTP5 era |

Two things this table settles for everything that follows.

**First: the streaming ceiling — an observed best, not a measured bus limit.** Across two engines the best cold **long-prompt** prefill I ever pulled out of the 95B was **2550** (Strata's pinned Ultra pack, the tuner's default prompt); the same pack read 4K prompts at **2797**. I quote the long-prompt number because every comparison in this article is long-prompt, and I have never measured the bus itself — so this is an *observed ceiling of two engines and four packs*, not a physical constant. Against that band, Qwen4 at baseline runs **2.4–2.6×** (6708 vs 2797/2550) on the standard bench, and still **1.8–1.98×** at 90% depth (5055 vs 2797/2550) — the direction holds at every depth even though my first draft's "≥ 2× every point" was 2% wrong at exactly that corner.

**Second: the decode numbers across engines are one class of physics.** 52.9 → 128.8 on Strata is the in-model **DMTP5** draft; 78 → 165 on chonk.cpp is its in-model **MTP**. Speculation multiplies a resident model; it does not rescue a byte-bound one. (Qwen4's own speedup comes from a *different* drafter — Part 2, Act II gets that exactly right after the audit, and shows why any "decode tok/s" headline without acceptance context is cherry-picking.)

The Strata run also closed the obvious audit: `strata tune auto --mode thorough` on the NemoChonk Ultra profile, 13 runs, 9.6 minutes — **already_fastest**, every candidate −0.0…−0.8%, preset kept (`recheck: keep`). There was no knob I was leaving on the table for the streaming kind. Its ceiling is real.

## Act III — prefill holds to 90% of a 256K window, and my depth probes were 10% shallow

The doubling claim has to survive long contexts, because that is what agents are. Cold unique-nonce probes at 30/60/90% of the 262 144-token window, baseline configuration:

| depth | target tok | actual pn | prefill t/s | decode t/s | ttft s |
|---:|---:|---:|---:|---:|---:|
| 30% | 78 643 | 78 589 | 6088 | 173.0 | ~12.9 |
| 60% | 157 286 | 157 040 | 5567 | 154.6 | ~28.4 |
| 90% | 235 929 | 235 929 | **5055** | 148.1 | ~46.8 |

Every point of the resident band is **1.8–2.4× the observed streaming ceiling** (6088/2550 = 2.39 at 30%, 5055/2550 = **1.98** at 90%) and far above the dense daily's ceiling. The MoE does not decay into last month's model as the window fills.

And here is where the instrument caught me lying, second time in two articles.

My cold-prompt generator sizes prompts by characters, so it needs a chars-per-token constant. I calibrated that constant on a short probe prompt: **2.55**. At scale, this tokenizer runs **2.82**. Result: the *first* set of "30/60/90%" runs had actually hit 27/54/81% — every depth number 10% shallower than its label, ttft understated, prefill flattered at the wrong depth. It looked fine, because shallow probes are, well, faster.

After recalibrating CPT to 2.82 the probes land within **0.2%** of target (max error 0.16%; the 90% run hits 235 929 tokens — dead-on) — and the baseline had to be fully re-shot. **The table above is the corrected run.** The first article's version of this trap was 4.0 chars/token against a real 2.85, which at least had the decency to fail loudly with a 400. This one was silent and shifted numbers by 10%. The general form, which I wish were printed above every benchmark script: **a constant calibrated on the easy case is wrong precisely in the hard case you are trying to measure.** Short prompts tokenize denser. Calibrate where you measure.

## Part 1 verdict

- **The two-species picture is the boundary the published rule was missing.** Streaming MoE (experts miss VRAM, pay the bus): my advice stands — on this class, the dense daily is still your agent, and the class's *observed* ceiling on this box is **2550–2797 t/s cold prefill** (best across two engines, four packs; the bus limit itself is not measured). Resident MoE (pack pinned): the arithmetic flips to active-parameter compute, and **Qwen4-35B-A3B doubles the dense daily on both axes at baseline** — 6708 vs 2548–3586 prefill, 218.1 vs ~111 decode, same 6/7 battery.
- **The law survives its own test.** "Speed = what is resident" predicted both campaigns; what failed was my sentence stating it without its regime. Boundary included: **residency decides the regime; the regime decides the arithmetic.**
- **The instrument audit is now two-for-two.** Chars-per-token calibrated on short prompts lied silently at scale; the depth table in this part only exists in its re-shot form.

**→ [Part 2 — one knob, a byte-identical proof, and the setup I kept](PART-2-tuner-scheme.md)**: the auto-tuner's single knob (+19%, and why "answers unchanged" is *verified* at battery length — matched request params — and where a dedicated 26K test drew the boundary of that claim), why decode on this model is a range (145–330) and the range is the mechanism, and the two-role setup — cloud architect + local builder — that turns all of these numbers into a reason to keep Qwen4 in production.

## Caveats, in full

- One box, one card, one week (22–27 Dec 2026). No universal claims; the regime argument is mechanical, the numbers are mine.
- Residency evidence is the engine's own startup accounting (full expert-cache coverage) plus measured prefill; I did **not** measure per-expert PCIe traffic directly, so "resident" describes the engine's state, as it reports it.
- No `drop_caches` (weights pinned; coldness = unique-nonce prompts). Different coldness definition from the chonk.cpp campaign — the two articles' tables are not interchangeable.
- The battery and bench quality numbers are normal-length tasks. Speed at 90% of window is measured; **recall/quality at 235K tokens is not certified** — that would need needle-style probes I have not run.
- The `6/7` parity is partly a harness ceiling (same grader quirk across three models); it cannot resolve small quality differences, and PPL remains unmeasurable on this server.
- The dense-daily and NemoChonk rows are from the previous campaign on the same box (same scripts, same harness); the Qwen4 rows were measured this week. Per-run logs: `RESULTS.md`.

## Sources (Part 1)

- Engine (server, tuner, presets): https://github.com/Niko1221/Strata
- Base model: https://huggingface.co/Qwen/Qwen4-35B-A3B
- Quant pack as run: https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF (`UD-IQ4_XS/` trunk + `UD-Q4_K_XL/` PLE shard; file sha256s in the results doc)
- The streaming kind: NemoChonk-Nano-95B-A7B (Mistral 5 Nano preview) — https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview · chonk.cpp quants https://huggingface.co/V3sr/NemoChonk-Nano-95B-A7B-chonk-GGUF · engine https://github.com/V3sr/chonk.cpp
- Strata NemoChonk run (26.12.2026): calibration dir `nemochonk-full-calibration-20261226-214449` (tune-auto JSON, preset `145739f7…`, recheck `keep`)
- arXiv — residency-as-speed (the law this part bounds): 2401.14361, 2509.07379; speculative-decoding class behind the decode rows: 2509.18362
- Previous article (the rule under revision): "Smaller file, slower model: a 95B MoE on a single RTX 3090"

*All speed numbers are my own measurements on this 3090 (temp 0, median-3, unique-nonce cold prompts; no drop_caches — see caveats). Calibration, bench, battery JSONs and depth CSVs: `RESULTS.md` appendix in this folder.*
