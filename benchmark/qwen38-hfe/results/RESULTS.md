# HFE post6 — results (run 20261130T111616Z)

Dataset: `hfe_public_112`, text-only subset → 48 tasks, 12 families, 10 categories.
Design: n=6 rollouts (t=0, seeds 2000-2005) x 2 arms: A = UD-IQ4_XS (serving), B = UD-Q4_K_XL.
Total 576 requests. dataset_sha256=c2d98bdae2053763eb553616b89bb3dd5b3694cfeb1fbde75d4dd1d92f3f5860.
Engine: Strata 0.1.69 linux cuda13. GPU RTX 3090. Profiles: main iq4_xs_256k, aux unsloth-ud-q4_k_xl.
Score: deterministic `score_hfe.py prog` (auto-score = conservative lower bound; 484-row audit pool kept for human_score).

## Accuracy (auto-score floor)
- A IQ4_XS:  108/288 = 37.5%  Wilson CI95 [32.1, 43.2]
- B Q4_K_XL: 111/288 = 38.5%  Wilson CI95 [33.1, 44.3]
- Paired McNemar exact (288 matching uuid x rollout cells, same seeds):
  discordant A-ok B-no = 13, A-no B-ok = 16, p = 0.711 → no difference.

## Reliability = self-consistency of 6 rollouts per task (the core question)
- Identical answer text 6/6: A 7/48 (15%), B 7/48 (15%). At t=0 the model is NOT deterministic
  (MoE routing/batching); the nondeterminism is identical for both quants.
- Consistent by correctness 6/6: A 38/48 (79%), B 39/48 (81%). Mixed tasks: A 10, B 9.
- "all 6 correct" / "all 6 wrong": A 13/25, B 14/25. → no reliability gap between quantizations.

## Per-family auto-score (delta = B - A)
T29  General Arithmetic        A 20.8  B 33.3  +12.5
T33  Constraint Satisfaction   A  0.0  B  0.0   +0.0
T200 Logical Deduction         A 91.7  B 100.0 +8.3
T225 Pragmatic Reasoning       A  0.0  B  0.0   +0.0
T308 Algorithmic/Symbolic      A 25.0  B 25.0   +0.0
T336 Commonsense/Physical      A  4.2  B  8.3   +4.2
T362 Spatial/Topological       A 58.3  B 45.8  -12.5
T371 Sequence Manipulation     A 54.2  B 54.2   +0.0
T429 Spatial Reasoning         A 91.7  B 100.0 +8.3
T466 Constraint Satisfaction   A  0.0  B  0.0   +0.0
T495 Algorithmic/Symbolic      A 87.5  B 75.0  -12.5
T502 Positional Tracking       A 16.7  B 20.8   +4.2

Deltas symmetric about zero (+12.5 vs -12.5); no systematic direction → noise, consistent with McNemar p=0.71.

## Scoring artifact (confirmed by hand)
- Pragmatic (T225) 0/0: FALSE NEGATIVE — answers semantically correct; scorer demands near-literal inclusion.
- Constraint Sat (T33,466) 0/0: REAL MISS — gold is an exact target sentence; the model writes a different one.
- Commonsense (T336) ~0: premise misread + hedging.
Auto-score conflates correct-but-verbose / true-miss / misread-premise. The auto-vs-human correction is
category-dependent and IDENTICAL for both arms → comparison stays unbiased.

## pass@k / pass^k (48 tasks, k=6)
auto:  A pass@6=48% pass^6=27% | B pass@6=48% pass^6=29%
v2:    A pass@6=60% pass^6=35% | B pass@6=58% pass^6=35%
→ both "can it get it in 6 tries" and "always right" are equal across quantizations.

## Audit of the recovery scorer v2 (stratified hand sample, n=8/direction)
- Recovered auto0->v2_1: 104 total. In-sample ~75% true (exact sequence "C,C,C,C,A,A,6...", "dealer button -> Heart",
  Pragmatic time-zones); ~25% false (Spatial gold="East" vs reflection answer; Constraint match only on the digit "1940").
- Demoted auto1->v2_0: 41 total. In-sample almost ALL are v2 errors: a short correct answer
  ("Bob is on Alan's immediate right") is killed because its token-coverage of a long gold is low;
  a near-exact sequence (one transposed char) is also killed. → v2 undercounts where auto was right.
CONCLUSION: automatic semantic correction is unreliable in both directions → not used as truth.
Even semantic judging is nontrivial (short-vs-verbose answer, near-exact strings).

## Robustness of the main finding
A vs B is indistinguishable under auto (McNemar p=0.711) AND under v2. The gap does NOT widen —
regardless of the scorer.
