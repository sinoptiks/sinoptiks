# We ran Google DeepMind's "Humanity's First Exam" on one RTX 3090 — two 4-bit quants are indistinguishable on reliability at our sample size

*One Qwen3.8-Flash-Next MoE, two 4-bit quantizations, 576 generations, one gaming GPU.*
*CC BY 4.0 · dataset SHA-256 `c2d98bd…` · engine Strata 0.1.69 (llama.cpp-family), RTX 3090 24 GB.*

![Four panels: the two 4-bit quants are indistinguishable (task-level CI −5.2…+3.1 pp); at t=0 the floor is the stack (85% text churn vs ~20% correctness flip); retries help a ~20% band, not the 52% floor; vs frontier family pass⁴ 18.6–92.4% as context only](figure/hfe-reliability-floor.png)

## TL;DR
Google DeepMind just launched **Humanity's First Exam (HFE)** — a benchmark that stops asking whether
a model *can* solve a simple task once, and asks whether it solves it **every single time** (the
"reliability floor"). We reproduced the text split on a single consumer GPU across two 4-bit
quantizations of the *same* MoE model. Three things fell out:

1. **We cannot separate the two 4-bit quantizations at this sample size.** IQ4_XS vs Q4_K_XL: 37.5% vs
   38.5%. With the **48 tasks** as the independent unit (not the 288 rollouts), the paired-difference 95% CI
   is **−5.2 … +3.1 pp** (cluster bootstrap); a **TOST** (90% CI −4.6 … +2.5 pp inside ±5) **establishes equivalence within ±5 pp** (margin set post-hoc, on the 90% CI). Absence of a
   detected gap here is a power limit, not proof that quantization in general is harmless.
2. **At temperature 0 the model changed its answer *text* on ~85% of tasks** across identical runs — but only
   **~20% changed whether they scored correct** (the rest flip wording, not right/wrong). That text churn is a
   reliability floor whose *best explanation* is MoE routing + inference-backend numerics, not bit-width.
3. **The grader is a floor too.** A whole "0%" category was a scoring artifact, not a capability gap.

Practical takeaway: among 4-bit options pick by **VRAM/speed**; budget retries *only where the model is
borderline*, and only if you have a **verifier** — retries can't rescue a task it never solves.

## 1. The benchmark everyone is talking about
HFE (DeepMind, 24 Nov 2026) is 544 elementary text+image prompts across 20 foundational capabilities,
organized into four-prompt perturbation families, with a live Kaggle leaderboard ranked by
**Family pass^4** and a community competition (to 15 Dec) asking for new questions today's models get wrong.
The headline finding from the launch coverage: frontier models *stumble on tasks humans get right almost
every time*. We wanted to see what a small, locally-served model does on it — and whether quantization
changes the picture.

## 2. Setup
- Model: Qwen3.8-Flash-Next (MoE). Serving: Strata 0.1.69 (Linux, CUDA 13), RTX 3090 24 GB.
- Two arms = two quantizations of the same weights: **A = UD-IQ4_XS**, **B = UD-Q4_K_XL**.
- Suite: HFE public text-only subset = **48 tasks** (12 families, 10 categories).
- **n = 6 rollouts per task**, temperature 0, seeds 2000–2005 → 48 × 6 × 2 = **576 generations**.
- One deterministic scorer applied identically to both arms. An `atexit` guard always returns the
  service to the production quant; the run is resumable and the dataset hash is logged.

## 3. Method — paired, not two independent samples
Every task is asked 6× to *both* arms on the same seed schedule. The **independent unit is the 48 tasks**, not
the 288 rollouts per arm — the six draws of a task are correlated — so the headline A-vs-B interval is a
**cluster bootstrap over tasks**; cell-level McNemar/Wilson are reported only as the naive reference. We also
report pass@6 (≥1 of 6) and pass^6 (all 6), family-level "all variants solved", and run-to-run text self-consistency.

## 4. Result 1 — no separable reliability difference between the two 4-bit schemes
| Arm | Accuracy | Wilson 95% CI | pass@6 | pass^6 (stable) |
|---|---|---|---|---|
| UD-IQ4_XS | 37.5% | 32.1 – 43.2 | 48% | 27% |
| UD-Q4_K_XL | 38.5% | 33.1 – 44.3 | 48% | 29% |

McNemar exact on the 288 rollout cells: discordant 13 vs 16, **p = 0.711**. But the **independent unit is
the task, not the rollout** (six correlated draws each), so the honest interval is a **cluster bootstrap over
the 48 tasks**: paired-difference 95% CI = **−5.2 … +3.1 pp** (half-width ~4.2 pp); the naive cell-level
±3.7 pp understated it. A **TOST** (two one-sided tests at α = 0.05 — the **90% CI** of the paired difference,
**−4.6 … +2.5 pp** — sitting inside ±5) **establishes equivalence within ±5 pp**, though not ±4 pp. (Method transparency: an earlier draft tested this equivalence on the **95% CI**, which fell just outside ±5 — the wrong statistic; a two-one-sided test uses the **90% CI**, shown here. The ±5 pp margin was also chosen **post-hoc**, not pre-registered, so read "within 5 pp" as a descriptive tolerance, not a pre-registered result.) At task level (any-pass) the arms
are discordant just 2 vs 2 (McNemar p = 1.00). Per-family deltas are symmetric about zero (+12.5 ↔ −12.5). The
data support "we cannot separate the two 4-bit schemes here," **not** "4-bit quantization never affects reliability."

## 5. Result 2 — the floor is the inference stack, not the bits
Only **15% of tasks (7/48)** produced an identical answer **text** across all 6 temperature-0 rollouts —
and that is **the same for both quantizations**. Text churn ≠ correctness churn: wording changed on ~85% of tasks, but *scored correctness* changed on only ~20% (10/48 for A, 9/48 for B; the rest are stable all-6-correct or all-6-wrong). At temperature 0 the seeds are inert, so every run-to-run difference is inference-stack non-determinism — batch composition, prefix/paged-KV cache, reduction order — not sampling. Our best explanation for it is MoE expert routing + inference-backend numerics, consistent with cited external evidence: engine-to-engine score shifts (The Silent Hyperparameter, arXiv 2605.19537; The Good, The Bad, and The Greedy, arXiv 2407.10457), greedy-decoding non-determinism (arXiv 2408.04667), and MoE routing signatures (arXiv 2603.11114). We did **not** isolate routing (single backend, no kernel instrumentation, no `--parallel 1`/cache-off control run), so the mechanism is best-explanation, not proof; pinning it needs a dense-model or single-stream, cache-off comparison. A model can be right-and-wrong on the same "easy" prompt without the weights changing — among the quantizations we tested. This is orthogonal to HFE's own floor: DeepMind sample at provider-default decoding, so most of their reported gap is ordinary sampling; we ran greedy (t=0) to strip sampling out and *still* saw 85% text churn — an additional, backend-only source of unreliability.

## 6. Result 3 — the grader is a floor too
The deterministic scorer is a **lower bound**, and a hand-audit of its **zero-scores** showed it conflates
three different things:
- **Correct but verbose (false negative).** Gold: *"possible due to time-zone differences on New Year's Eve."*
  Model: *"…Sydney and your hometown are in different time zones… near the New Year boundary."* Auto-scored 0.
- **Genuine miss.** The target is an exact sentence; the model writes a different one.
- **Misread premise.** The model assumes actions were already taken when the question asks about *right now*.

We tried an automatic semantic-recovery pass and rejected it: it invents matches on stray digits and
kills short-but-correct answers — imprecise in **both** directions. So we publish the conservative floor
and refuse to print a single "true" accuracy from an unvalidated grader. We applied one identical scorer to both
arms and answer lengths are near-identical (CTIR ≈ 1.00, §7), so any verbosity false-negative should hit both
arms *similarly* — but we did not hand-label a per-arm sample to prove the bias is equal (a 50-zero audit is
the right next step). By contrast, DeepMind audited their own deterministic judge (Gemini 3.1 Pro, t=0) and
found only ~3% of failed rollouts arguably correct — a low, hand-checked false-negative rate. Our scorer is
far simpler, so its zeros stay un-audited and we publish the floor. (This is the same format-sensitivity problem the LLM-as-a-judge literature keeps rediscovering.)

## 7. Result 4 — quantization does not inflate reasoning *between 4-bit schemes*
A strong 2026 result shows low-bit quantization can preserve accuracy while **inflating chain-of-thought
length** (the CoT Token Inflation Ratio), measured *quantized vs full-precision* (arXiv 2606.25519). Between our two 4-bit
schemes, reasoning length was flat: inflation ratio **B/A = 1.00 (mean) / 1.03 (median)** (medians 4120 vs
4227 **characters** — a token proxy, not tokens; at n=48 these medians sit well inside each other's spread, so
read the ratio as ≈1). So on this model the token-inflation tax is a quant-vs-full-precision effect, not a
cost of choosing one 4-bit variant over another. A unified llama.cpp quantization study (arXiv 2601.14277) finds size/quality tradeoffs vary little among 4-bit families — though perplexity can itself hide quantization damage (arXiv 2606.03002), so a flat length ratio is not proof of full equivalence.

## 8. Where a local model sits vs the leaderboard
DeepMind's paper ranks 18 frontier models (Table 4) by **family pass⁴** (all 16 rollouts of a 4-prompt family correct);
its headline *Family Reliability Gap* = family pass@4 − family pass⁴ spans 7.6–80.1 pp, and family pass⁴
ranges **18.6% → 92.4%** across those 18 models. Our text-only, 12-family subset — a small-n *indicative*
number, **not** the official full-HFE metric — put
family-level all-variants-solved at A 25% / B 17%, and task-stable pass^6 at A 27% / B 29%. **These are not
comparable to the leaderboard's Family pass^4** — different metric (6 rollouts vs 4), different sample (a
12-family English text subset that skews easy), and an auto-score floor — so we make **no** placement claim
against frontier scores. The only defensible reading is internal: the two 4-bit arms are not separable at our
sample size, and family-level A 25 / B 17 (n=12) is untested context — task-level pass^6 is the tested comparison.

## 9. Related work
Citations verified against the arXiv API; a fuller annotated list is in `results/RELATED_WORK.md`.

| Work (arXiv) | Tie to this note |
|---|---|
| *Humanity's First Exam* — DeepMind (blog/dataset) | the benchmark; "reliability floor" framing |
| Quantization Inflates Reasoning — 2606.25519 | CTIR (quant vs full-prec); we add a 4-bit-vs-4-bit null |
| Which Quantization Should I Use? (llama.cpp) — 2601.14277 | picking a quant by VRAM/speed |
| Perplexity Can Miss SAE Feature Damage Under Quantization — 2606.03002 | standard metrics have blind spots |
| The Silent Hyperparameter — 2605.19537 | inference backends shift scores (up to ~16pp) |
| Non-Determinism of "Deterministic" LLM Settings — 2408.04667 | the t=0 non-determinism finding |
| The Good, The Bad, and The Greedy — 2407.10457 | evaluation must not ignore non-determinism |
| Task-Conditioned Routing Signatures in Sparse MoE — 2603.11114 | MoE routing as the instability source |
| Towards Reproducible LLM Evaluation — 2410.03492 | the Wilson / paired-uncertainty framing |
| Grader Non-Determinism — 2606.26185 | graders are themselves non-deterministic |
| Format-Induced Inconsistency in LLM-as-a-Judge — 2605.16023 | verbose-but-correct false negatives |
| Evaluating Scoring Bias in LLM-as-a-Judge — 2506.22316 | scoring bias |
| Beyond Pass@k: Breadth-Depth Metrics — 2510.08325 | the pass^k framing |
| Reliability-Aware Adaptive Self-Consistency — 2601.02970 | cost of sampling-to-vote (retries) |
| A Taxonomy for Data Contamination in LLMs — 2407.08716 | caveat on any public benchmark score |

## 10. Takeaways for practitioners
- Pick your 4-bit quant by **VRAM and speed**, not by fear of losing reliability — we cannot separate the two
  4-bit schemes here (though a 4-bit-vs-8-bit/BF16 comparison, which we did not run, is a different question).
- Don't trust temperature-0 determinism. Sampling k helps **only on the ~20% of tasks the model gets right
  *sometimes***; the ~52% it never solves are not recovered by retries, and harvesting pass@6 (48%) over pass^6
  (27%) needs a **verifier** to pick the right sample (arXiv 2601.02970).
- Report **reliability (pass^k, run-to-run agreement)** next to accuracy — it is the thing that bites agents. Also: pass@k overstates a single-shot deployment (arXiv 2510.08325), and sampling-to-vote has a real cost to budget (arXiv 2601.02970).
- Treat auto-scores as a **floor**; audit the failures before believing a "0%".

## 11. Limitations
48 text tasks / 12 families is the **independent unit** (the 576 rollouts are 6 correlated draws each, not
independent samples); one MoE on one GPU, English suite, multimodal split excluded. One backend, so
cross-backend variance is cited not measured, and **routing was never isolated** (no `--parallel 1`/cache-off
control run). Single run per arm — server-state drift unmeasured. **No higher-precision (Q8/BF16) anchor**: we
compare two 4-bit schemes, not 4-bit-vs-full-precision. Auto-score is a floor whose verbosity bias we *expect*
similar across arms (near-equal answer lengths) but did not hand-verify per arm. Family-level numbers are small-n.

## Reproducibility
Dataset `hfe_public_112.jsonl` (our text-only 48, drawn from DeepMind's official 112-prompt public split,
CC BY 4.0), SHA-256
`c2d98bdae2053763eb553616b89bb3dd5b3694cfeb1fbde75d4dd1d92f3f5860` (CC BY 4.0). Raw rollouts,
deterministic scores, the audited recovery attempt, runner and scorer are released under **CC BY 4.0**;
engine binaries are not redistributed.

## Support
If a number here saved you a wasted evening of tuning, [keep the 3090 spinning](https://www.buymeacoffee.com/sinoptiks) —
it converts directly into electricity, weekends, and the time to run every A/B twice. Everything stays open
(CC BY 4.0) either way.

## Links
- Code, raw outputs, deterministic scorer, and the reproducible notebook:
  https://github.com/sinoptiks/sinoptiks/tree/main/benchmark/qwen38-hfe
- Data mirror (CC BY 4.0) on Kaggle:
  https://www.kaggle.com/datasets/oleksandrkyrychenko/qwen38-hfe
- This article (rendered):
  https://github.com/sinoptiks/sinoptiks/blob/main/benchmark/qwen38-hfe/results/ARTICLE.md

*#LLM #Quantization #ModelEvaluation #HumanitysFirstExam #LocalLLM #Reliability #MoE #llamacpp #Unsloth*
