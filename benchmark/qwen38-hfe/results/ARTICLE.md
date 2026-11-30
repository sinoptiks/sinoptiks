# We ran Google DeepMind's "Humanity's First Exam" on one RTX 3090 — between two 4-bit quants, the quant isn't what moved reliability

*One Qwen3.8-Flash-Next MoE, two 4-bit quantizations, 576 generations, one gaming GPU.*
*CC BY 4.0 · dataset SHA-256 `c2d98bd…` · engine Strata 0.1.69 (llama.cpp-family), RTX 3090 24 GB.*

## TL;DR
Google DeepMind just launched **Humanity's First Exam (HFE)** — a benchmark that stops asking whether
a model *can* solve a simple task once, and asks whether it solves it **every single time** (the
"reliability floor"). We reproduced the text split on a single consumer GPU across two 4-bit
quantizations of the *same* MoE model. Three things fell out:

1. **Between two 4-bit quantizations, the quant isn't what moved reliability.** IQ4_XS vs Q4_K_XL:
   37.5% vs 38.5%; paired McNemar **p = 0.711** (paired-difference 95% CI ≈ ±3.7pp). We detect no gap — not a proof that quantization *in general* is safe, only that at 4-bit these two schemes are indistinguishable.
2. **At temperature 0 the model changed its answer on ~85% of tasks** across repeated identical runs —
   a reliability floor whose *best explanation* is MoE routing + inference-backend numerics, not the
   weights' bit-width.
3. **The grader is a floor too.** A whole "0%" category was a scoring artifact, not a capability gap.

Practical takeaway: budget for **retries (pass@k)**, not for a "bigger" quant.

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
Every task is asked 6× to *both* arms on the same seed schedule, so we compare cell-by-cell.
Wilson 95% CIs; **McNemar exact** on discordant pairs (the right test for two methods on the same items);
pass@6 (≥1 of 6) and pass^6 (all 6); family-level "all variants solved"; and run-to-run self-consistency.

## 4. Result 1 — quantization does not move reliability
| Arm | Accuracy | Wilson 95% CI | pass@6 | pass^6 (stable) |
|---|---|---|---|---|
| UD-IQ4_XS | 37.5% | 32.1 – 43.2 | 48% | 27% |
| UD-Q4_K_XL | 38.5% | 33.1 – 44.3 | 48% | 29% |

McNemar exact: discordant 13 vs 16, **p = 0.711**. Paired-difference 95% CI ≈ **−3.7pp … +3.7pp** —
this bounds any A-vs-B reliability gap below ~4pp; note this is *not* the per-arm Wilson CI (for paired items, the paired CI is the relevant one). Per-family deltas are symmetric about zero (+12.5 ↔ −12.5): where one quant leads, the other leads elsewhere. There is no reliability gap between a "smaller" and a "larger" 4-bit scheme **at this granularity** on this model.

## 5. Result 2 — the floor is physics, not bits
Only **15% of tasks (7/48)** produced an identical answer text across all 6 temperature-0 rollouts —
and that is **the same for both quantizations**. Our best explanation is MoE expert routing + inference-backend numerics (custom CUDA kernels, prefix caching, batch-dependent reductions), consistent with — and cited to — external evidence: engine-to-engine score shifts (The Silent Hyperparameter, arXiv 2605.19537; The Good, The Bad, and The Greedy, arXiv 2407.10457), greedy-decoding non-determinism (arXiv 2408.04667), and MoE routing signatures (arXiv 2603.11114). Within our single backend we did not instrument routing directly; the claim is best-explanation, not proof. A model can be right-and-wrong on the same "easy" prompt without the weights changing at all. The quant is the wrong variable to tune.

## 6. Result 3 — the grader is a floor too
The deterministic scorer is a **lower bound**, and a hand-audit of its **zero-scores** showed it conflates
three different things:
- **Correct but verbose (false negative).** Gold: *"possible due to time-zone differences on New Year's Eve."*
  Model: *"…Sydney and your hometown are in different time zones… near the New Year boundary."* Auto-scored 0.
- **Genuine miss.** The target is an exact sentence; the model writes a different one.
- **Misread premise.** The model assumes actions were already taken when the question asks about *right now*.

We tried an automatic semantic-recovery pass and rejected it: it invents matches on stray digits and
kills short-but-correct answers — imprecise in **both** directions. So we publish the conservative floor
and refuse to print a single "true" accuracy from an unvalidated grader. (This is the same format-sensitivity
problem the LLM-as-a-judge literature keeps rediscovering.)

## 7. Result 4 — quantization does not inflate reasoning *between 4-bit schemes*
A strong 2026 result shows low-bit quantization can preserve accuracy while **inflating chain-of-thought
length** (the CoT Token Inflation Ratio), measured *quantized vs full-precision* (arXiv 2606.25519). Between our two 4-bit
schemes, reasoning length was flat: inflation ratio **B/A = 1.00 (mean) / 1.03 (median)** (medians 4120 vs
4227 chars). So on this model the token-inflation tax is a quant-vs-full-precision effect, not a
cost of choosing one 4-bit variant over another. A unified llama.cpp quantization study (arXiv 2601.14277) finds size/quality tradeoffs vary little among 4-bit families — though perplexity can itself hide quantization damage (arXiv 2606.03002), so a flat length ratio is not proof of full equivalence.

## 8. Where a local model sits vs the leaderboard
DeepMind's leaderboard ranks by **Family pass^4**, currently ~18.5% (bottom) to ~90.7% (top). Our
text-only, 12-family subset — a small-n *indicative* number, **not** the official full-HFE metric — put
family-level all-variants-solved at A 25% / B 17%, and task-stable pass^6 at A 27% / B 29%. Read
directionally: a 24 GB, single-GPU, 4-bit MoE lands near the **bottom band** of frontier HFE scores,
and the two quantizations are not separable at our sample size. Family-level A 25 / B 17 (n=12) is
untested context only — task-level pass^6 is the tested comparison. (Protocol differs — 12 text families,
6 rollouts, auto-score floor, one llama.cpp-family backend — so treat as context, not a rank.)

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
- Pick your 4-bit quant by **VRAM and speed**, not by fear of losing reliability — it didn't move here.
- Don't trust temperature-0 determinism. If correctness matters, **sample k and vote / retry** (pass@k).
- Report **reliability (pass^k, run-to-run agreement)** next to accuracy — it is the thing that bites agents. Also: pass@k overstates a single-shot deployment (arXiv 2510.08325), and sampling-to-vote has a real cost to budget (arXiv 2601.02970).
- Treat auto-scores as a **floor**; audit the failures before believing a "0%".

## 11. Limitations
12 text families of one MoE on one GPU, English suite, multimodal split excluded; one backend (so
cross-backend variance is cited, not measured); single run per arm (seeds cover sampling, not server-state
drift); auto-score is a floor with a known quant-independent bias; family-level numbers are small-n.

## Reproducibility
Dataset `hfe_public_112.jsonl` (text-only 48), SHA-256
`c2d98bdae2053763eb553616b89bb3dd5b3694cfeb1fbde75d4dd1d92f3f5860` (CC BY 4.0). Raw rollouts,
deterministic scores, the audited recovery attempt, runner and scorer are released under **CC BY 4.0**;
engine binaries are not redistributed.

## Links
- Code, raw outputs, deterministic scorer, and the reproducible notebook:
  https://github.com/sinoptiks/sinoptiks/tree/main/benchmark/qwen38-hfe
- Data mirror (CC BY 4.0) on Kaggle:
  https://www.kaggle.com/datasets/oleksandrkyrychenko/qwen38-hfe
- This article (rendered):
  https://github.com/sinoptiks/sinoptiks/blob/main/benchmark/qwen38-hfe/results/ARTICLE.md

*#LLM #Quantization #ModelEvaluation #HumanitysFirstExam #LocalLLM #Reliability #MoE #llamacpp #Unsloth*
