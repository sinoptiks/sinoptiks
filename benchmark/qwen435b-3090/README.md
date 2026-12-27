# A 35B MoE doubled my dense model on the same 3090 — and exposed the hidden premise in a rule I published

*A follow-up to "Smaller file, slower model". Last month I wrote that an agent on one card should stay on its dense daily, because MoE loses on re-prefill. This month a 35B MoE ran the same harness on the same card and beat it on both axes. Nothing was wrong with my law; something was wrong with how I stated it. Plus: an auto-tuner found +19% with one knob and proved it by not changing a single byte of output — and my own prompt generator lied about context depth for the second time in a row.*

![35B MoE on one RTX 3090 — residency decides the regime; the decode range is the mechanism; the setup I kept](qwen435b-infographic.png)

## The sentence I published, and the model that came for it

Here is my own paragraph, from the previous article, verbatim:

> **Agentic work / frequent long re-prefill → stay on the dense daily model.** An agent that re-reads big contexts constantly is prefill-bound, and there, a dense model on one card beats any "95B for the same price."

It was true. Every number behind it was measured cold, median of three, on my 3090. What I did not write down is the premise the paragraph was silently about: **it was only ever about a streaming MoE** — one whose experts do not fit and pay a PCIe trip per routed token. In my head the rule had quietly graduated from *"this regime loses"* to *"MoE loses"*.

**Qwen4-35B-A3B** came for it. 35B total, ~3B active, MoE — same card, same harness, same 7-task agentic battery, 256K window. Tuned prefill: **6082–7487 tok/s** vs the dense daily's 2548–3586. Decode, battery median: **215 vs ~111**. Both axes. The rule did not transfer — and the reason it did not is the best argument I have found all month for stating a law with its boundary in the sentence.

As usual, the interesting parts are where I caught my own instruments lying. There are two this time, and they are earlier than you expect.

## What ran

| | |
|---|---|
| GPU | NVIDIA **RTX 3090**, 24 GB, power limit 370 W, driver 620.73.04 |
| CPU / RAM | Intel **Core Ultra 7 265K** (20 threads) / **125 GiB** DDR5 |
| OS | CachyOS, CUDA 13.5 |
| Engine | **Strata** 0.2.44 — control 0.1.96, engine 0.1.94 (q4-lite backend) |
| Model | **Qwen4-35B-A3B**, Unsloth **UD-IQ4_XS** quant pack (trunk `trunk40` 19.9 GB + **PLE** shard UD-Q4_K_XL 11.5 GB), 256K window |

Run configuration (both baseline and tuned): `--spec 2 --max-context 262144 --kv int8 --kv-resident 32768 --expert-cache auto --prefill <knob> --ple-io direct --ple-gguf <UD-Q4_K_XL shard 2>`, vision off. `--spec 2` is required by the native IQ pack; speculation runs **in-model** (see Act IV). Sampling is the model card's thinking preset (temp 1.0 / top_p 0.95 / top_k 20) — the server injects it from its built-in model-card table, which I audited against the card rather than trusting.

**Methodology — the boring guarantee.** Standard bench: 22 requests, versioned protocol and corpus. Battery: 7 agentic tasks, temp 0, seed 42, 3 reps, keyword-graded. Depth probes: unique-nonce cold prompts (verified `cache_n ≈ 0`), temp 0, median of 3, engine-side prefill/decode counters with wall-clock agreeing <0.5%. One deliberate difference from the chonk.cpp article: **no `drop_caches`** — Strata pins weights resident (VRAM+RAM), so coldness here means *uncached prompts*, not dropped page cache. Do not mix these two tables with the chonk cold-campaign numbers without this note.

## Act I — the two species of MoE on 24 GB

Last month's law was: **speed = what is resident in VRAM**. It explained four quants of a 95B streaming MoE, where every "smaller file" bet lost because the savings came out of the expert cache.

Qwen4-35B-A3B tests the other side of that law — the regime the law was always implicitly about. An IQ4_XS pack of a 35B model is small enough that **everything is pinned**: the engine's own KV-streaming stats from a live session show `92.2% / 93.8% of block reads hit VRAM`, and the log lines never show the expert-fetch degraded path. No PCIe trips. Different species.

And once residency holds, the arithmetic flips:

- A **streaming** MoE's prefill is byte-traffic: you pay for experts crossing the bus, and the prefill-vs-length curve is flat because bytes-per-token don't care how far apart positions are. Compute capacity is irrelevant; you are a network card.
- A **resident** MoE's prefill is compute again — and compute scales with **active** parameters. With ~3B active per token, a 35B MoE computes *less* than my dense 27B daily per token, at the same byte traffic that no longer exists.

| | prefill t/s | decode (battery median) | battery |
|---|---:|---:|---:|
| Qwen3.8-Flash-Next UD-IQ4_XS 256K (dense daily) | 2548–3586 | ~111 | 6/7 |
| NemoChonk Q6_K-MXFP4 95B (**streaming** MoE) | ~1500–2300 | ~107 | 6/7 |
| **Qwen4-35B-A3B UD-IQ4_XS 256K (resident MoE, tuned)** | **6082–7487** | **215.4** | **6/7** |

Same battery, same grader, same box. The 3B-active MoE beats the dense daily by ~2× on *both* axes — including the re-prefill axis where my published paragraph said it would lose.

### The streaming kind, in data: Mistral's Nano ran on both engines

The 95B in that table is **NemoChonk-Nano-95B-A7B** — Mistral's *Mistral 5 Nano* preview (95B total / ~7B active, Gated-DeltaNet hybrid). I ran it twice on this card: through chonk.cpp (the previous article's campaign) and through Strata. Same box, cold, temp 0, median-of-3 throughout:

| engine / build | pack | cold prefill t/s | decode t/s | notes |
|---|---|---:|---:|---|
| **chonk.cpp** Q6_K-MXFP4 ★ | 52.2 GB GGUF | 2262 / 2190 / 2158 (30/60/90% of 128K) | 78 base → **~165** in-model MTP | speed tracked MoE-cache residency (10.4 GB), not file size |
| **chonk.cpp** UD-Q3_K_XL | 49.9 GB GGUF | 1472 (−35%) | ~80 | smaller file, slower model — the format loss |
| **Strata** Ultra pack (KV q8 + DMTP5 draft) | 49 GB `.strata` | **2550** (pp_cold 2737, pp4k 2797) | **128.8** median (127.6–136.4 across 5 runs) | VRAM peak 23 908 / 24 576 MiB — pinned to the teeth; RSS 45.3 GB |
| Strata, earlier 128K profile | 47 GB `.strata` | — | 52.9 | external club-3090 receipt #2325 — pre-DMTP5 era |

Two things this table settles for the comparison that follows. First, the streaming ceiling is the same whichever engine serves it: the best cold prefill I ever pulled out of the 95B was **2550**, and even that only on the pinned Strata pack — Qwen4's resident prefill band **6082–7487** is 2.4–2.9× above the *best case* of the streaming kind, not above some unlucky configuration of it. Second, the decode numbers across engines are the same physics as Act IV: 52.9 → 128.8 on Strata is the in-model DMTP5 draft doing what Qwen4's MTP heads do, and Strata's own tuner confirmed the setup was already optimal (`tune auto --mode thorough`, 13 runs: *already_fastest*, candidates −0.0…−0.8% — preset kept).

**The law survived; my sentence didn't.** Residency decides the regime. The regime decides the arithmetic. A rule published without its boundary condition is a guess with citations.

## Act II — the tuner, one knob, and the proof I actually cared about

Baseline was my hand-tuned config — including `--prefill 4096`, a chunk size I had inherited from another profile and never revisited. Then I ran the engine's own calibrator and did not touch anything for 16 minutes: `strata tune auto --mode thorough --goal speed --use coding` — 29 engine runs, measured noise floor 1.3%, a candidate kept only if it beat the floor by +3.0% in 3/3 rounds.

| candidate | knob | verdict |
|---|---|---|
| Larger prompt chunks | `--prefill auto:32768` | **WINNER +18.5%** (3/3 rounds) |
| More KV resident in VRAM | `--kv-resident 65536` | −0.0% (1/3) |
| Control thread on last core | — | −0.1% |
| Lazy conversation allocation | — | −0.0% |
| Fewer CPU helper threads | — | −0.0% |
| Expert-cache rebalance / forget speed / spec window | — | never tried (can change answers) |

One knob. In the tuner's exclusive runs (service stopped, no contention): long-prompt prefill **7248.8 tok/s** (+18.7% composite), decode **199.2 → 197.7** — *flat, +0.1%*, exactly as it should be: chunking only touches prompt processing. On the standard bench: 16K prompt **6708 → 7487 t/s (+11.6%)**, time-to-first-token **2.451 → 2.197 s (−10.4%)**, short and 4K prompts inside noise (a 4K prompt already fit the old 4096 chunk). At 90% of the 256K window, prefill **5055 → 6082 t/s (+20.3%)**, ttft ~47 → ~39 s — the 32K chunk holds to the top of the window.

But the speed was not the interesting part. The preset class is **`exact`**, and Strata doesn't take that word on faith — the calibration harness re-runs the answer set and compares bytes. And I checked it the hard way myself: **all 21 battery repetitions after calibration are byte-identical to before calibration. Zero token differences** across tool-call emission, JSON schemas, state traces, everything. Quality score 11/12 both before and after; battery 6/7 both.

That byte-identity is the whole reason a +19% knob is safe to apply at every start. A speedup you cannot bound with output identity is a bet. This one was checked, and it was free.

**Hook worth stealing from the tuner:** it never touched decode, KV layout, or the expert cache — those *were* the tuned state (from a previous tuning of the dense daily family), and within noise they stayed. A tuner's most useful output is sometimes "leave the rest alone."

## Act III — the instrument strikes twice: my depth probes were 10% shallow

The depth table above (30/60/90% of the window) is the *second* time I measured it.

My cold-prompt generator sizes prompts by characters, so it needs a chars-per-token constant. I calibrated that constant on a short probe prompt: **2.55**. At scale, this tokenizer runs **2.82**. Result: my "30/60/90%" baseline runs had actually hit 27/54/81% — every depth number 10% shallower than its label, ttft understated, prefill flattered at the wrong depth. It looked fine, because shallow probes are, well, faster.

After recalibrating CPT to 2.82 the probes land within 0.1–0.3% of target (the 90% run hits 235 929 tokens — dead-on) — and the baseline had to be fully re-shot. The tables in this article are the corrected runs.

This is the **second time in two articles** this exact trap bit me — last month it was 4.0 chars/token against a real 2.85, which turned a "90% of context" probe into a 400 error. That time it announced itself loudly; this time it was silent and shifted numbers by 10% instead of failing. The general form, which I wish were printed above every benchmark script: **a constant calibrated on the easy case is wrong precisely in the hard case you are trying to measure.** Short prompts tokenize denser. Calibrate where you measure.

The first trap of the series was the same shape (a shell variable pinned `-b 4096` while I blamed the engine for a micro-batch cap), and the second article had a third (a "YaRN 2×" section that turned out to be inert extrapolation, killed before publishing). Three acts of self-audit in two months; this is act four, written by the same instrument that keeps failing the way it knows how to fail.

## Act IV — the decode number is a range, and the range is the story

The engine log from a live agent session, same service, two requests:

```text
prompt 85587 tokens …, 216 generated in 655 ms (329.8 tok/s), drafts accepted 164 of 228
prompt 85948 tokens …, 232 generated in 1145 ms (202.7 tok/s), drafts accepted 85 of 159
KV streaming: 92.2% / 93.8% of block reads hit VRAM
```

Same model, same config, minutes apart: **329.8 vs 202.7 tok/s**. The variable is **draft acceptance** — 72% vs 53%. Speculation here is in-model: Qwen4 ships MTP heads inside the same weights, the path the FastMTP/EAGLE class describes (arXiv:2509.18362, 2401.15077), which matters because bolting an *external* draft model onto a VRAM-starved card can lose outright by bloating expert activation (arXiv:2506.20675). Here the draft costs nothing resident, so acceptance is the only lever — and acceptance is *content-dependent*: code that continues predictably gets accepted; diverse filler does not.

So the honest decode line for this model on this card:

| workload | decode t/s |
|---|---:|
| cold, diverse corpus, 30–90% depth | **145–170** |
| agentic battery median (temp 0) | **215.4** |
| live conversation, acceptance 53% | ~203 |
| live conversation, acceptance 72% | ~330 |

Any of these four could be the "X tok/s" in some other post's headline. I am reporting the distribution, because the distribution *is* the mechanism. The peak is not the product.

**Battery: 6/7 — the third model in a row at 6/7.** Same harness quirk every time: `emit_tool_call` demands the literal string `edit_file`; every model so far emits a correct bare-JSON tool call and eats the miss. At this point the honest reading is that my battery has a ceiling artifact: three different models, three different architectures, identical 6/7 — the harness is saturated and what it cannot say is whether 6/7 = 6/7 in *capability*.

**What I refuse to report:** perplexity, still. The server exposes no `prompt_logprobs`; the PPL harness sits written and unusable, same as the last two articles. Quality beyond the battery stays unmeasured, symmetrically, for every model.

## Act V — the full Strata test stack, including the harness that audits engines

Everything above came out of a standing test stack on this box, not one-off runs:

| harness | what it measures | rigor knobs |
|---|---|---|
| **Standard bench** | 22 requests: prefill/decode/ttft at short/4K/16K + 12 quality probes | versioned corpus (`e75eff8b…`) + protocol id; quality scored 11/12 |
| **Agentic battery** | 7 tool/JSON/state tasks ×3 reps | temp 0, seed 42, keyword-graded, same harness across 3 models |
| **Depth probes** | prefill/decode/ttft at 30/60/90% of window | unique-nonce cold prompts, `cache_n ≈ 0` verified, engine-side counters vs wall-clock <0.5% |
| **Engine A/B sweep** | engine builds against each other, model fixed | **pre-registered** design (PREREGISTRATION.md before any run), N=12 × 2 passes, **ABBA order** to cancel time drift, one sudo window, always restores the production engine+service on exit |

The sweep harness deserves one sentence of praise it would not get in most posts: it pre-registers its hypotheses and arms *before* touching the box, and its rollback is part of the script. When my own engine A/B later disagreed with expectation, the argument had nowhere to hide — the design was fixed before the first token. Same discipline as the auto-tuner in Act II: measure the noise floor first (1.3% on this PC), then only believe wins that clear it by a margin.

## Bottom line — which Strata model, and in which scheme

Two ways I actually run agents on this card, both live-tested, and they do not want the same model.

**Solo local model — one model, full tools, everything it touches.** Winner: **Qwen3.8-Flash-Next UD-IQ4_XS 256K** (the dense daily): prefill **2548–3586 t/s**, decode **~111 t/s** battery median, 256K window, 6/7 battery. It has been through every campaign in this series as the reference column, its behavior across long tool-chain sessions is the one I have the most baseline bytes on — and it is what this box serves in production by default.

**Scheme "Architect + local executor" — two roles, no shared context, cloud plans, local builds.** Winner: **DeepSeek V4.1 Flash (1214)** as Architect + **Qwen4-35B-A3B UD-IQ4_XS 256K** as the local Builder. The contract is enforced by tooling, not vibes: the Architect session runs with **read/glob/grep/lsp/task only** — no edit, no write, no bash, so it *cannot* touch the filesystem; every change it wants becomes a `[PLAN]`; execution is delegated through the task role to the local model, which holds full access. The cloud share stays at **1–2% of the work**, capped at $0.20 warn / $1.00 hard per session; the local side costs strictly $0. Live-verified: a delegated task came back executed by the strata model, confirmed by the subagent itself.

And the economics are not incidental — they are the design. Because the Architect never browses, never pastes logs, and never re-reads the repo (its context is exactly what the digest gives it, hard-capped at 5K tokens), the token bill for the same finished task runs **80–90% below** what the identical work costs when a cloud agent does it end-to-end: the repetitive bulk — file reading, grepping, running commands, re-feeding context after every tool result — is precisely what leaves the paid API and lands on free local compute. What survives in the cloud bill is the part that was worth renting: judgment. In practice my DeepSeek line items are tens of cents per session, where solo-cloud for the same DevOps load is dollars.

### Five reasons the split earns its keep — each one checkable

**1. Security: the paid model is structurally incapable of touching anything.** DeepSeek's own platform policy (effective 2026-11-11) allows training on submitted inputs and outputs unless a separate written agreement says otherwise — so every repo dump pasted into a solo-cloud agent is both a leak and a training donation. My egress is engineered, not hoped for: the Architect sees only the ≤5K-token digest, the protocol forbids secrets/internal hostnames/IPs in anything outbound, and the Architect has **no write, no edit, no bash** — an indirect prompt injection (arXiv:2302.12173) that poisons the Architect lands on a model that cannot execute, cannot write, and cannot see the machine. Tool-execution risk is exactly where agent risk lives (ToolEmu, arXiv:2309.15817) — so it lives here, on a box that never ships tool results to anyone. Honest nuance, cited against myself: local-by-default is not automatically private either (Illusion of Local Privacy, arXiv:2609.18526) — what protects me is the *engineered boundary*, which is why it is enforced by tooling flags rather than by prompt etiquette.

**2. Fewer hallucinations, because verification is cross-model.** Draft-then-verify beats draft-only (Chain-of-Verification, arXiv:2309.11495), and heterogeneous ensembles beat the strongest single model (Mixture-of-Agents, ICLR 2025, arXiv:2406.04692; multi-agent debate, ICML 2024, arXiv:2305.14325). My loop is that structure with two bodies: the Architect plans *without file access* — it cannot quietly confabulate a repo layout it never saw, every claim it makes is either from the digest or gets asked for; the Builder then executes literally and is *required* to report plan-vs-reality mismatches. A hallucinated path or flag dies at the first real command, in free tokens.

**3. Faster tasks, because the heavy loops are local.** The builder re-reads the repo between plan and patch at **6082–7487 t/s prefill**, runs commands and tests in-process — no API RTT per tool round, no rate-limit queue, no per-token meter discouraging a second test run. Cloud-agent speed is p95 across someone else's infra; local executor speed is the number in this article.

**4. More responsive to steering, because iteration costs $0.** Direction changes mid-task are the point of agentic work — and every "actually, rethink" in a solo-cloud session is another metered full-context call. Here the expensive channel is reserved for genuine decision points ($0.20 warn / $1.00 hard per session), while reruns, retries, and "try the other approach" all happen locally at zero marginal cost. The model you can rerun for free is the model you actually iterate with — that is where the *system* feels responsive, not in raw t/s.

**5. Robustness: different families fail differently — which is the whole trade.** Model errors are substantially correlated — models agree on the *same wrong answer* about 60% of the time when both err, and shared architecture/provider is a main driver (Correlated Errors in LLMs, ICML 2025). DeepSeek ≠ Qwen (different labs, different lineages) is therefore load-bearing: the pair decorrelates mistakes in a way two models from one family would not. With the honest ceiling included — multi-model gains are bounded by a co-failure floor (arXiv:2606.27288), so picking a *diverse* pair is the design decision, not adding more models — and the same two-view pressure shows up in security research as its own task: privacy-conscious delegation between local and cloud models (PAPILLON, NAACL 2025). The literature's "open problem" is my Tuesday. Plus, the unglamorous one: the day my internet died, the Builder kept working; solo-cloud setups don't have that sentence.

And this is where the article's headline number earns its keep: the Builder's bottleneck is exactly what Qwen4 doubled — re-reading big file sets between plan and patch. **6082–7487 t/s prefill, 215 t/s battery decode (145–330 cold-to-warm)** means `[PLAN]` → read the repo → `[DIGEST]` round-trips are nearly free, while the Architect spends money only on the parts worth paying for. The earlier finding survives its practical test: the resident MoE is not a demo — it is the executor half of the setup I keep.

## Verdict

- **The executor default has changed.** Qwen4-35B-A3B UD-IQ4_XS, `--prefill auto:32768` applied at every start (preset `89cc1e2b`, class `exact`): ~2× the dense daily's prefill and ~2× its decode battery median, at the same battery score and byte-identical tuned-vs-baseline answers. It won the argument it entered to lose — and became the local half of my standing setup (Bottom line).
- **The streaming-MoE advice still stands — for the streaming species.** If the pack does not fit and experts pay PCIe trips (the 95B case), the old arithmetic holds: prefill is bus-bound and the dense daily is still your agent. The one-line law, boundary included this time: *residency decides the regime; the regime decides the arithmetic.*
- **Run the tuner, then trust the class, not the claim.** +19% off one knob is nice; "exact" verified by 21/21 byte-identical outputs is what let me apply it without re-litigating every answer.
- **Meta-lesson, now twice confirmed and once escalated:** calibrate every constant *at the scale where you measure*, and publish your laws with their boundaries — a rule stated past its regime is just a guess with a benchmark attached.

## Caveats, in full

- One box, one card, one day. No universal claims; the regime argument is mechanical, the numbers are mine.
- The tuned *standard bench* ran with a live agent session on the same engine → conservative floor. The tuner's exclusive long-prompt prefill (7248.8 tok/s, service stopped) is the clean upper reference. Depth probes and battery ran idle.
- No `drop_caches` (weights pinned; coldness = unique-nonce prompts). Different coldness definition from the chonk.cpp campaign — the two articles' tables are not interchangeable.
- The battery and bench quality numbers are normal-length tasks. Speed at 90% of window is measured; **recall/quality at 235K tokens is not certified** — that would need needle-style probes I have not run.
- The `6/7` parity is partly a harness ceiling (same grader quirk across three models); it cannot resolve small quality differences, and PPL remains unmeasurable on this server.

## Sources

- Engine (server, tuner, presets): https://github.com/Niko1221/Strata
- Base model: https://huggingface.co/Qwen/Qwen4-35B-A3B
- The streaming kind: NemoChonk-Nano-95B-A7B (Mistral 5 Nano preview) — https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview · chonk.cpp quants https://huggingface.co/V3sr/NemoChonk-Nano-95B-A7B-chonk-GGUF · engine https://github.com/V3sr/chonk.cpp
- Strata NemoChonk run (26.12.2026): calibration dir `nemochonk-full-calibration-20261226-214449` (tune-auto JSON, preset `145739f7…`, recheck `keep`)
- Quant pack as run: https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF (`UD-IQ4_XS/` trunk + `UD-Q4_K_XL/` PLE shard; file sha256s in the results doc)
- Cloud architect in the two-role scheme: DeepSeek-V4.1-Flash-1214 — https://api-docs.deepseek.com/news/news261214
- arXiv — in-model MTP / speculative class: 2509.18362, 2401.15077; the external-draft caveat on VRAM-starved MoE: 2506.20675; residency-as-speed (the law this article bounds): 2401.14361, 2509.07379
- arXiv — the two-role scheme: indirect prompt injection 2302.12173 · agent tool-risk sandboxing 2309.15817 · verification reduces hallucination 2309.11495 · multi-agent debate 2305.14325 · Mixture-of-Agents 2406.04692 · co-failure ceiling for multi-model gains 2606.27288 · locality is not automatically private 2609.18526; correlated errors across providers: "Correlated Errors in Large Language Models", ICML 2025 (PMLR v267, kim25e); local↔cloud privacy delegation as a task: PAPILLON, NAACL 2025
- DeepSeek platform privacy policy (API data may be used for training absent a separate agreement): https://cdn.deepseek.com/policies/zh-CN/deepseek-open-platform-privacy-policy.html
- Previous article (the rule under revision): "Smaller file, slower model: a 95B MoE on a single RTX 3090"

*All speed numbers are my own measurements on this 3090 (temp 0, median-3, unique-nonce cold prompts; no drop_caches — see caveats). Calibration, bench, battery JSONs, depth CSVs and the exact preset: `~/Documents/muse-bench/`.*
