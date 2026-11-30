# Hacker News — title + text (paste-ready)

**Title:** Temperature 0 isn't deterministic: reliability A/B of two 4-bit Qwen quants on DeepMind's HFE

**Text:**
We ran the text subset of Google DeepMind's new "Humanity's First Exam" (HFE) on a single RTX 3090 and
compared two 4-bit quantizations of one MoE model (Unsloth UD-IQ4_XS vs UD-Q4_K_XL), n=6 rollouts per
task at temperature 0 (576 generations).

Headlines:
- No reliability gap between the quants: 37.5% vs 38.5%, paired McNemar exact p = 0.711; with the 48 tasks as
  the independent unit the cluster-bootstrap CI on the difference is −5.2…+3.1 pp; a TOST (90% CI
  −4.6…+2.5 pp ⊂ ±5) establishes equivalence within ±5 pp, not ±4.
- At temperature 0 the model emitted an identical answer text on only 15% of tasks across 6 runs
  (consistent-by-correctness 79–81%), identical for both quantizations. MoE routing + inference-backend
  numerics — consistent with arXiv 2408.04667 and 2605.19537.
- The scorer is itself a floor: one category auto-scored 0% and a hand-audit found mostly verbose-but-
  correct answers failing a near-literal matcher. We built a semantic-recovery scorer and rejected it
  (recovered ~104 rows, wrongly demoted ~41) — it is imprecise in both directions. Reported accuracy is
  a lower bound.
- pass@6 = 48% vs pass^6 = 27–29%. But 52% of tasks (25/48) were never solved in 6 — retries only help the
  ~20% borderline band, and only with a verifier.

What we are NOT claiming: this is not the full 544-prompt HFE (48 text-only tasks), one backend, one
run per arm, one GPU, one MoE. The frontier HFE paper (family pass⁴) runs 18.6–92.4% across 18 models; our
12-family, 6-rollout, auto-scored subset uses a different metric/sample, so it's context, not a rank. We could
be wrong about the grader breakdown — the raw rollouts are public, check us.

Method, 576 raw rollouts, the deterministic scorer, the rejected recovery scorer, and a CPU-only
notebook that reproduces every number: https://github.com/sinoptiks/sinoptiks/tree/main/benchmark/qwen38-hfe
(CC BY 4.0; data mirror on Kaggle.)
