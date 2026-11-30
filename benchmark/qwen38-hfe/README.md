# Qwen3.8-Flash-Next — text-reasoning reliability benchmark

Does 4-bit quantization widen the **reliability gap**? A paired A/B on one MoE model.
One model, two quantizations, identical prompts, identical seeds.

## Headline
| Arm | Accuracy | Wilson 95% CI | pass@6 | pass^6 | consistent 6/6 |
|---|---|---|---|---|---|
| UD-IQ4_XS | 37.5% | 32.1–43.2 | 48% | 27% | 79% |
| UD-Q4_K_XL | 38.5% | 33.1–44.3 | 48% | 29% | 81% |

Paired McNemar exact: discordant 13 vs 16, **p = 0.711** → no difference. Conclusion is robust to the
scorer (holds under the conservative floor and an exploratory recovery pass). Full write-up:
`results/ARTICLE.md`; numbers and audit: `results/RESULTS.md`.

## Setup
- Model: Qwen3.8-Flash-Next MoE; engine Strata 0.1.69 (Linux, CUDA 13); GPU RTX 3090 24 GB.
- Suite: `hfe_public_112`, text-only subset = 48 tasks / 12 families / 10 categories.
- Rollouts: n = 6 per task, temperature 0, seeds 2000–2005, two arms → 576 requests.
- Deterministic scorer applied identically to both arms.

## Contents
- `data/raw-{A,B}-*.jsonl` — raw model outputs per rollout (arm, uuid, family, category, rollout, seed, gold, content, reasoning_chars, finish).
- `data/scores-prog.jsonl` — deterministic auto-score (conservative floor) + method.
- `data/adjudicate-v2.jsonl` — same rows plus an exploratory recovery score (`v2_score`) documented as *imprecise*; do not treat as ground truth.
- `scripts/run_hfe.py` — runner (arms, service switch, `atexit` restore, resumable, logs dataset sha).
- `scripts/score_hfe.py` — deterministic scorer (`prog` stage + metrics).
- `scripts/adjudicate_v2.py` — exploratory recovery pass + flip sampling used in the audit.
- `results/RESULTS.md`, `results/ARTICLE.md`.

## Reproduce
```sh
python3 scripts/run_hfe.py            # needs a local Strata server on 127.0.0.1:5001 (both profiles)
python3 scripts/score_hfe.py <run> prog
python3 scripts/adjudicate_v2.py
```

## Integrity
Dataset `hfe_public_112.jsonl` SHA-256
`c2d98bdae2053763eb553616b89bb3dd5b3694cfeb1fbde75d4dd1d92f3f5860`.
Per-file hashes: `SHA256SUMS`.

## License
CC BY 4.0 — see `LICENSE`. Engine binaries not redistributed; only outputs and derived scores.
