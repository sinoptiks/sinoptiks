# Part 2 — One knob, a byte-identical proof, and the setup I kept

*Part 2 of 2. [Part 1](PART-1-two-species.md) established the physics and the baseline: two species of MoE, an observed 2550–2797 t/s streaming ceiling measured on two engines, and Qwen4-35B-A3B doubling my dense daily **before any tuning**. This part is the engineering: the auto-tuner's single knob and the honest scope of its byte-identity proof, why "decode tok/s" on this model is a range rather than a number, and the two-role setup that turns the doubling into a reason to keep Qwen4 in production.*

![One knob, the decode range, and the two-role setup — tuner proof, mechanism, scheme](qwen435b-infographic.png)

## Where Part 1 left it

For this part to audit on its own, three sentences of inheritance:

1. **Residency decides the regime.** Qwen4-35B-A3B UD-IQ4_XS (35B total / ~3B active) runs with **full expert residency** on the 3090 — the engine's startup journal: `filling the GPU's expert cache (10240 experts, 16.25 GiB of VRAM)`, every expert on the card (Part 1, Act I has the accounting). Prefill is compute, and compute scales with active parameters. Same card, cold prompts, 256K window.
2. **At baseline** it runs 6708 t/s prefill (standard 16K bench) vs the dense daily's 2548–3586, and **218.1** t/s battery-median decode vs ~111 — both axes, before I tuned anything.
3. **Every speed claim uses** temp 0, median-of-3, unique-nonce cold prompts, no `drop_caches` (weights pinned; see Part 1's methodology and caveats). The tuned numbers below inherit all of that, plus one changed flag.

The run configuration is Part 1's table with exactly one difference: `--prefill 4096` → `--prefill auto:32768` (preset `89cc1e2b`, applied at every start). Everything else — `--spec 2`, `--kv-resident 32768`, `--expert-cache auto`, PLE shard, sampling preset — is byte-for-byte the baseline command.

## Act I — the tuner, one knob, and the proof I actually cared about

Baseline was my hand-tuned config — including `--prefill 4096`, a chunk size I had inherited from another profile and never revisited. Then I ran the engine's own calibrator and did not touch anything for 16 minutes: `strata tune auto --mode thorough --goal speed --use coding` — 29 engine runs, measured noise floor 1.3%, a candidate kept only if it beat the floor by +3.0% in 3/3 rounds.

| candidate | knob | verdict |
|---|---|---|
| Larger prompt chunks | `--prefill auto:32768` | **WINNER +18.5%** (3/3 rounds) |
| More KV resident in VRAM | `--kv-resident 65536` | −0.0% (1/3) |
| Control thread on last core | — | −0.1% |
| Lazy conversation allocation | — | −0.0% |
| Fewer CPU helper threads | — | −0.0% |
| Expert-cache rebalance / forget speed / spec window | — | never tried (can change answers) |

One knob. In the tuner's exclusive runs (service stopped, no contention): long-prompt prefill **7248.8 tok/s** (+18.7% composite), decode **199.2 → 197.7** — *flat, +0.1%*, exactly as it should be: chunking only touches prompt processing. On the standard bench: 16K prompt **6708 → 7487 t/s (+11.6%)**, time-to-first-token **2.451 → 2.197 s (−10.4%)**, short and 4K prompts inside noise (a 4K prompt already fit the old 4096 chunk).

The gain holds across the whole depth range Part 1 mapped — the corrected baseline tables from both parts line up on the same CSVs:

| depth | prefill base → tuned | decode base → tuned | ttft base → tuned |
|---:|---|---|---|
| 30% (78 589 tok) | 6088 → **7342** (+20.6%) | 173.0 → 169.9 | 12.9 → 10.9 s |
| 60% (157 040 tok) | 5567 → **6644** (+19.3%) | 154.6 → 155.2 | 28.4 → 23.6 s |
| 90% (235 929 tok) | 5055 → **6082** (+20.3%) | 148.1 → 145.3 | 46.8 → 38.9 s |

The 32K chunk holds to the top of the window: at 90% of 256K the model still prefills at **6082 t/s** — 2.2–2.4× the streaming kind's observed long-prompt best (2550–2797). For scale at a comparable *fraction* (not the same depth — the windows differ): the streaming kind's own 90%-of-128K probe ran 2158.

But the speed was not the interesting part. The preset class is **`exact`**, and Strata doesn't take that word on faith — the calibration harness re-runs the answer set and compares bytes. And I checked it the hard way myself: **all 21 battery repetitions after calibration are byte-identical to before calibration. Zero token differences** across tool-call emission, JSON schemas, state traces, everything. Quality score 11/12 both before and after; battery 6/7 both.

**Now the honest boundary on that claim, which an external audit earned — and a dedicated test then measured.** Battery prompts are short: a ≤4K prompt fits inside even the *old* 4096 chunk, so the 21/21 identity proved *no-regression at battery length*, nothing about the long-prompt path. So we ran the missing test (27 Dec, night): 3 deterministic cold prompts of ~26K tokens, temp 0, seed 42, one run per prompt per config with the request payload pinned byte-identical across both phases, baseline chunk 4096 vs tuned `auto:32768`, full `reasoning + content` byte-hashed (artifact set `identity16k-20261227-224312/`, retained locally). **Byte-identity at 26K fails.** The pairs share only the first 5–18% of the reasoning stream (140–380 chars), then diverge into different token counts (1406 vs 1454, and so on). But — all **3/3 pairs reach the same conclusion**: same dominant anomaly class, same evidence lines, same 3-bullet answer. And the boundary is now principled, not empirical: a prompt inside one 4096 chunk sees *identical batch shapes* under both presets — identical floating-point reduction order — which is exactly why 21/21 byte-matched; at 26K the baseline runs 7 chunks and the tuned one runs 1, batch shape perturbs FP summation by ULPs, and greedy decoding flips a token at the first sensitive fork. The prompt-lookup drafter cannot cause this (every drafted token is verified). **Corrected claim, final form: class `exact` is a within-one-chunk guarantee. Past it, the tuned config answers the same question with the same evidence — a different sample, not a different model.** "Byte-identical answers at 256K" is now a claim we measured and refused.

A second audit pass then arrived with the *opposite* alarm: the uploaded raw battery showed only 6/21 matching finals. The auditor was right about its file and wrong about the pair — the uploaded baseline was the day's first battery, an `effort: xhigh` exploration run whose request shaping alone changes output form (bare JSON vs fenced JSON), while the tuned capture used the article's params. Re-paired with its matched twin (both effort-null), the record reads as published: **21/21 finals *and* 21/21 reasoning streams identical**. The lesson stings: raw files are only an audit trail if the pairs match — so both runs are documented by label here, and the files (battery JSONs included) are retained locally for verification. Same audit asked for an A-vs-A control on the 26K pilot, and the existing artifacts answer it without a re-run: every battery task is stable across its own three reps (7/7 in both files, text and reasoning), and the two independent phase-A restarts emitted reasoning identical over the full 1392 characters the shorter run produced. Greedy decode here does not wander between restarts — so the 26K divergence traces to the config, not to noise. The test script runs ×2 per prompt anyway; a direct control costs seven minutes.

**Hook worth stealing from the tuner:** it never touched decode, KV layout, or the expert cache — those *were* the tuned state (from a previous tuning of the dense daily family), and within noise they stayed. A tuner's most useful output is sometimes "leave the rest alone." And when the same tuner on the *streaming* model came back `already_fastest` (Part 1, Act II — 13 runs, every candidate ≤ −0.8%), that was the same instrument saying "there is no knob here" — which is how you know the 2550–2797 observed ceiling is regime, not neglect.

## Act II — the decode number is a range, and the range is the story

The engine log from a live agent session, same service, two requests:

```text
prompt 85587 tokens = 0 reused + 85587 read in 13917 ms (6149.9 tok/s), 216 generated in 655 ms (329.8 tok/s), drafts accepted 164 of 228
prompt 85948 tokens = 85802 reused + 146 read in 163 ms (894.4 tok/s), 232 generated in 1145 ms (202.7 tok/s), drafts accepted 85 of 159
KV streaming: 92.2% / 93.8% of block reads hit VRAM
```

Same model, same service, seconds apart: **329.8 vs 202.7 tok/s decode.** The difference is speculative-acceptance: 72% of proposed drafts accepted in the first request (repetitive tool-chain content), 53% in the second. Map the whole territory:

| condition | decode t/s | draft acceptance |
|---|---:|---|
| cold diverse corpus, 30–90% depth probes | **145–173** | prompt-lookup, hard content |
| battery median, tuned config (7 tasks × 3) | **215.1** (baseline: 218.1) | mixed |
| live session, tool-chain repeat (53%) | **203** | 85/159 |
| live session, repetitive content (72%) | **329.8** | 164/228 |

The band spans **2.3× (145 → 330 t/s)** — two honest headlines from the same model, same weights, same config, seconds apart.

**Where the drafts come from — and a correction my first draft got wrong.** This pack serves **without** an MTP layer and without an external draft model: `--spec 2` selects the engine's built-in **suffix/prompt-lookup drafter**. Drafts are continuations looked up in the recent context; every draft token is still verified against the model, so the output distribution is unchanged by construction; and, per the engine's own docs, the ~1 GiB a draft layer would occupy is handed back to the expert cache — part of how all 10 240 experts fit on the card (Part 1, Act I). A prompt-lookup drafter also *explains* the range directly: acceptance runs high exactly when the continuation echoes earlier text (tool-chain templates: 72%) and low on fresh content (53%). The MTP references in the NemoChonk rows are genuine — that model serves real in-model MTP/DMTP5 drafts (arXiv:2509.18362) — but nothing in Qwen4's numbers depends on MTP; the class literature here is the speculative-decoding survey (arXiv:2401.15077), and arXiv:2506.20675 stays relevant for the *external*-draft cautionary case that this profile simply does not have.

**The reporting rule I now hold myself to:** a single decode number without its acceptance context is cherry-picking. Report the distribution, and state which point of it you are quoting.

## Act III — how the harness keeps itself honest

The depth probes and the tuner share a discipline that deserves one sentence it would not get in most posts: hypotheses and arms are pre-registered *before* touching the box, and rollback is part of the script (this pattern comes from my engine A/B sweep design — ABBA arms, fixed before the first token). When a result disagrees with expectation, the argument has nowhere to hide. Same discipline as Act I: measure the noise floor first (1.3% on this PC), then only believe wins that clear it by a margin. And the depth traps — twice now, one per article (Part 1, Act III) — are why every constant in the harness is calibrated at measurement scale, not at convenience scale.

## Bottom line — solo vs scheme: the two questions split, and two different winners

The honest verdict is two verdicts, because the question "which model" has two different answers depending on whether the model is alone or in a pair.

**Solo local model — one model, full tools, everything it touches.** Winner: **Qwen3.8-Flash-Next UD-IQ4_XS 256K** (the dense daily). And the criterion is **incumbency, stated plainly**: the model with the longest validated track record under my long tool-chain sessions — it has been through every campaign in this series as the reference column, and its behavior is the one I have the most baseline bytes on. This is *not* a speed or quality verdict: by every table in these two parts, Qwen4 is the faster model at the same battery score. If you weight measured throughput over accumulated trust, the solo row flips — that trade is yours, and I am naming it instead of hiding it behind the word "winner".

**Scheme "Architect + local executor" — two roles, no shared context, cloud plans, local builds.** Winner: **DeepSeek V4.1 Flash (1214)** as Architect + **Qwen4-35B-A3B UD-IQ4_XS 256K** as the local Builder. The contract is enforced by tooling, not vibes: the Architect session runs with **read/glob/grep/lsp/task only** — no edit, no write, no bash, so it *cannot* touch the filesystem; every change it wants becomes a `[PLAN]`; execution is delegated through the task role to the local model, which holds full access. The cloud share stays at **1–2% of the work**, capped at $0.20 warn / $1.00 hard per session; the local side costs strictly $0. Live-verified: a delegated task came back executed by the strata model, confirmed by the subagent itself.

And the economics are not incidental — they are the design. Because the Architect never browses, never pastes logs, and never re-reads the repo (its working set is the digest plus narrow on-request reads, hard-capped in cost), my **billing estimate** — not a controlled A/B run, and I will not pretend otherwise — is that the token bill for the same finished task runs **80–90% below** what the identical work costs when a cloud agent does it end-to-end (tens of cents vs dollars per session across my DevOps mix): the repetitive bulk — file reading, grepping, running commands, re-feeding context after every tool result — is precisely what leaves the paid API and lands on free local compute. What survives in the cloud bill is the part that was worth renting: judgment. In practice my DeepSeek line items are tens of cents per session, where solo-cloud for the same DevOps load is dollars.

### Five reasons the split earns its keep — each one checkable

**1. Security: a much smaller blast radius — with the real attack path named.** DeepSeek's own platform policy (effective 2026-11-11) allows training on submitted inputs and outputs unless a separate written agreement says otherwise — so every repo dump pasted into a solo-cloud agent is both a leak and a training donation. My egress is engineered, not hoped for: the Architect's default context is the digest (the protocol forbids secrets/internal hostnames/IPs outbound) and it has **no write, no edit, no bash** — an injection that poisons the Architect cannot directly execute, write, or exfiltrate from the cloud side, and tool-execution risk itself (ToolEmu, arXiv:2309.15817) lives entirely on my box, which never ships tool results to anyone. **What the audit correctly caught: this is not immunity.** The Architect does have a `task` tool and read-only repo visibility, so a poisoned Architect *can* smuggle instructions forward inside a `[PLAN]` — the channel is the plan text itself. What stands between that and damage is the Builder side: plans are human-readable by design, the Builder is required to report plan-vs-reality mismatches, every diff lands where I can see it, and cost caps bound the loop. That is defense-in-depth against injection, not a structural impossibility — and I now say so in exactly those words, because the stronger claim was the one an auditor would take apart first. Second honest nuance, cited against myself: local-by-default is not automatically private either (Illusion of Local Privacy, arXiv:2609.18526) — what protects me is the engineered boundary, enforced by tooling flags, not by prompt etiquette.

**2. Fewer hallucinations, because verification is cross-model.** Draft-then-verify beats draft-only (Chain-of-Verification, arXiv:2309.11495), and heterogeneous ensembles beat the strongest single model (Mixture-of-Agents, ICLR 2025, arXiv:2406.04692; multi-agent debate, ICML 2024, arXiv:2305.14325). My loop is that structure with two bodies: the Architect plans from the digest, with read-only lookups on request and **no write of any kind** — a claim about the repo it cannot source either way gets asked for rather than confabulated at, and it cannot act on whatever it believes; the Builder then executes literally and is *required* to report plan-vs-reality mismatches. A hallucinated path or flag dies at the first real command, in free tokens.

**3. Faster tasks, because the heavy loops are local.** The builder re-reads the repo between plan and patch at **6082–7487 t/s prefill**, runs commands and tests in-process — no API RTT per tool round, no rate-limit queue, no per-token meter discouraging a second test run. Cloud-agent speed is p95 across someone else's infra; local executor speed is the number in this article.

**4. More responsive to steering, because iteration costs $0.** Direction changes mid-task are the point of agentic work — and every "actually, rethink" in a solo-cloud session is another metered full-context call. Here the expensive channel is reserved for genuine decision points ($0.20 warn / $1.00 hard per session), while reruns, retries, and "try the other approach" all happen locally at zero marginal cost. The model you can rerun for free is the model you actually iterate with — that is where the *system* feels responsive, not in raw t/s.

**5. Robustness: different families fail differently — which is the whole trade.** Model errors are substantially correlated — models agree on the *same wrong answer* about 60% of the time when both err, and shared architecture/provider is a main driver (Correlated Errors in LLMs, ICML 2025). DeepSeek ≠ Qwen (different labs, different lineages) is therefore load-bearing: the pair decorrelates mistakes in a way two models from one family would not. With the honest ceiling included — multi-model gains are bounded by a co-failure floor (arXiv:2606.27288), so picking a *diverse* pair is the design decision, not adding more models — and the same two-view pressure shows up in security research as its own task: privacy-conscious delegation between local and cloud models (PAPILLON, NAACL 2025). The literature's "open problem" is my Tuesday. Plus, the unglamorous one: the day my internet died, the Builder kept working; solo-cloud setups don't have that sentence.

And this is where Part 1's headline number earns its keep in production: the Builder's bottleneck is exactly what Qwen4 doubled — re-reading big file sets between plan and patch. **6082–7487 t/s prefill, 215.1 t/s battery decode (145–330 cold-to-warm)** means `[PLAN]` → read the repo → `[DIGEST]` round-trips are nearly free, while the Architect spends money only on the parts worth paying for. The earlier finding survives its practical test: the resident MoE is not a demo — it is the executor half of the setup I keep.

## Verdict

- **The executor default has changed.** Qwen4-35B-A3B UD-IQ4_XS, `--prefill auto:32768` applied at every start (preset `89cc1e2b`, class `exact` — a *within-one-chunk* class, see Act I): ~2× the dense daily's prefill and ~2× its decode battery median, at the same battery score; answers byte-identical at battery length, and at 26K the test says: same conclusions (3/3), different bytes — measured, not assumed.
- **The streaming-MoE advice still stands — for the streaming species** (Part 1). If the pack does not fit and experts pay PCIe trips (the 95B case), the old arithmetic holds: prefill is bus-bound (observed ceiling 2550–2797 here, two engines, four packs), and the dense daily is still your agent. The one-line law, boundary included: *residency decides the regime; the regime decides the arithmetic.*
- **Run the tuner, then trust the class — and its measured scope.** +19% off one knob is nice; "exact" verified by 21/21 byte-identical battery outputs is what let me apply it without re-litigating every answer — and the dedicated 26K test drew the line where it actually breaks: same conclusions, not the same bytes (Act I). And when it says `already_fastest` — as it did on the streaming pack — believe it: that is the instrument telling you the wall is where the regime says it is.
- **Meta-lesson, now twice confirmed:** calibrate every constant *at the scale where you measure* (Part 1, Act III), and publish your laws with their boundaries — a rule stated past its regime is just a guess with a benchmark attached.

## Caveats, in full

- One box, one card, one week (22–27 Dec 2026). No universal claims; the regime argument is mechanical, the numbers are mine.
- **Identity boundary (was the open check, now measured):** at ≤4K prompts tuned = baseline byte-for-byte (21/21 finals *and* reasoning, matched request params — pairing story in Act I); at ~26K prompts they **diverge** past a 5–18% shared prefix while reaching the same conclusions in 3/3 probes. Class `exact` = within-one-chunk guarantee. The 26K test was single-run pilot; A-vs-A determinism is separately evidenced (7/7 reps stable, cross-restart prefix 1392/1392). Artifacts (battery JSONs, identity-test set `identity16k-20261227-224312/`, calibration logs) are retained locally and available on request — sha256 manifest and verification recipes: `AUDIT.md`.
- The 80–90% cloud-token saving is a **billing estimate**, not a controlled A/B run.
- The standard-bench raw JSON was not retained; those numbers were transcribed live and are documented in the appendix. The battery JSONs, depth CSVs and full calibration logs are retained locally (engine logs contain host-specific paths, which is why they are not published) — available on request.
- The tuned *standard bench* ran with a live agent session on the same engine → conservative floor. The tuner's exclusive long-prompt prefill (7248.8 tok/s, service stopped) is the clean upper reference. Depth probes and battery ran idle.
- No `drop_caches` (weights pinned; coldness = unique-nonce prompts). Different coldness definition from the chonk.cpp campaign — the two campaigns' tables are not interchangeable (Part 1 has the full methodology note).
- The battery and bench quality numbers are normal-length tasks. Speed at 90% of window is measured; **recall/quality at 235K tokens is not certified** (Part 1 caveats).
- The `6/7` parity is partly a harness ceiling (same grader quirk across three models); it cannot resolve small quality differences, and PPL remains unmeasurable on this server.
- The 80–90% cloud-token saving is measured on *my* task mix (DevOps/repo work with heavy file loops) against solo-cloud runs of comparable tasks — the direction is structural (bulk loops move off the meter), the exact percentage is workload-dependent.

## Sources

*Part 1's sources (engines, model repos, NemoChonk runs, residency/MTP arXiv) are listed there; not repeated. This part adds:*

- Cloud architect in the two-role scheme: DeepSeek-V4.1-Flash-1214 — https://api-docs.deepseek.com/news/news261214
- arXiv — speculative decoding behind the decode range: 2401.15077 (class survey — covers Qwen4's prompt-lookup drafting); 2509.18362 (MTP — applies to the **NemoChonk** rows' in-model drafts, *not* to Qwen4's profile); 2506.20675 (external drafts can lose on VRAM-starved MoE — a case this profile avoids by having no draft layer at all)
- arXiv — the two-role scheme: indirect prompt injection 2302.12173 · agent tool-risk sandboxing 2309.15817 · verification reduces hallucination 2309.11495 · multi-agent debate 2305.14325 · Mixture-of-Agents 2406.04692 · co-failure ceiling for multi-model gains 2606.27288 · locality is not automatically private 2609.18526; correlated errors across providers: "Correlated Errors in Large Language Models", ICML 2025 (PMLR v267, kim25e); local↔cloud privacy delegation as a task: PAPILLON, NAACL 2025
- DeepSeek platform privacy policy (API data may be used for training absent a separate agreement): https://cdn.deepseek.com/policies/zh-CN/deepseek-open-platform-privacy-policy.html
- Part 1: [Two species of MoE on one RTX 3090](PART-1-two-species.md) · Previous article: "Smaller file, slower model: a 95B MoE on a single RTX 3090"

*All speed numbers are my own measurements on this 3090 (temp 0, median-3, unique-nonce cold prompts; no drop_caches — see caveats). Calibration, bench, battery JSONs, depth CSVs and the exact preset: `RESULTS.md` appendix in this folder.*
