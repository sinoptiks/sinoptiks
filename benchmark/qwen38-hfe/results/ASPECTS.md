# Aspects matrix — every facet of the dataset & artifacts, mapped to an angle

Dataset = HFE public text split (48 tasks, 12 perturbation families, 10 capability categories),
n=6 rollouts, temperature 0, seeds 2000–2005, two quantizations (A=UD-IQ4_XS, B=UD-Q4_K_XL) of one
Qwen3.8-Flash-Next MoE on one RTX 3090; artifacts = raw rollouts, deterministic scores, the rejected
v2 recovery scorer, the CPU Kaggle kernel, the public Kaggle data mirror.

| # | Aspect | What we observe | Treatment | Audience | Hype hook | Caveat |
|---|--------|-----------------|-----------|----------|-----------|--------|
| 1 | Text-only slice of a brand-new DeepMind benchmark | 48 of 544 prompts, multimodal excluded | scope statement | everyone | "Ran DeepMind's HFE on a gaming GPU" | not full HFE |
| 2 | DeepMind's 4-prompt perturbation families | all variants per family tested | family-level pass | eval researchers | "easy task, every variation" | 12 families = small-n |
| 3 | Paired design, same tasks & seeds | 576 generations, identical seeds both arms | McNemar exact | stats-literate | "the correct test, not two bar charts" | single run per arm |
| 4 | Two 4-bit quantizations, same weights | A 37.5% vs B 38.5% | Wilson CI + McNemar | local-LLM | "smaller vs larger 4-bit: no gap (p=0.71)" | auto-score is a floor |
| 5 | temperature = 0 | identical answer text on only 15% (7/48) | self-consistency | everyone | "'temperature 0 = deterministic' is false" | MoE+backend; one stack measured |
| 6 | Same-seed answer churn | consistent by correctness 79–81% | run-to-run agreement | agentic | "right 4 of 5 times on the same prompt" | — |
| 7 | Accuracy level itself | ≈38% both arms, weak-ish | floor estimate | everyone | "even 'easy' tasks land ~38%" | real accuracy higher (scorer) |
| 8 | Finish reasons | A: 287 stop / 1 length | truncation sanity | eval | "no length-truncation confound" | arm A shown |
| 9 | Category structure (Pragmatic/Constraint-Sat/Commonsense/Positional) | failures non-uniform | per-family table | eval | "it's format vs competence vs premise" | scorer conflates the three |
| 10 | Per-family deltas | symmetric about 0 (+12.5 ↔ −12.5) | noise characterization | eval | "±10% swings are noise, not signal" | small-n |
| 11 | raw-A/B.jsonl (full rollouts) | every output released | open data | repro/research | "we show all 576, not a cherry-pick" | CC BY 4.0, PII-free |
| 12 | scores-prog.jsonl (deterministic scorer) | one rule, both arms | reproducibility | repro | "rerun our numbers exactly" | lower bound |
| 13 | adjudicate-v2.jsonl (rejected smarter scorer) | recovered 104, broke 41 | explicit negative result | eval/ML | "we built a better grader and threw it out" | hand-audited, small |
| 14 | hand-audit of scorer flips | recovery precision ~75%, demotions ~0% correct | trust analysis | eval | "auto-semantic-fixing lies in both directions" | n=8/direction |
| 15 | Chain-of-thought length (CTIR) | B/A = 1.00 mean, 1.03 median | ratio | quant/serving | "4-bit doesn't bloat reasoning (vs full-prec does)" | complements 2606.25519 |
| 16 | pass@6 vs pass^6 | pass@6 48%; pass^6 27/29 | reliability metric | agentic | "can-solve vs can-solve-every-time" | k=6 only |
| 17 | Family all-variants / task-stable | A 25/B 17% fam; 27/29% task | reliability metric | community | "how a 24 GB 4-bit card measures on the floor" | different metric/sample — indicative, not a rank |
| 18 | Frontier reference (family pass⁴, Table 4) | 18.6% → 92.4% | context | everyone | "frontier still stumbles at the floor" | different metric/sample — not a rank |
| 19 | CPU Kaggle kernel | reproduces every number, stdlib only | accessibility | everyone | "re-run our whole study with no GPU" | no model inference |
| 20 | Public Kaggle data mirror | download verified (zip) | discoverability | everyone | "data also on Kaggle" | competition entry needs identity verif |
| 21 | Single consumer GPU + KV offload | 23.5 GB model on 24 GB card; long ctx spills | infra honesty | local-LLM | "one RTX 3090, 256K ctx" | decode drops at long ctx (separate note) |
| 22 | Unsloth Dynamic quants | UD-IQ4_XS / UD-Q4_K_XL | reproducibility of weights | local-LLM | "public quants anyone can fetch" | engine-specific routing |
| 23 | MoE architecture | Qwen3.8-Flash-Next MoE | mechanism | MoE-serving | "MoE routing is why t=0 wobbles" | routing not instrumented directly |

Audiences (ranked fit): (1) local-LLM (Unsloth/llama.cpp/r/LocalLLaMA), (2) agentic-LLM practitioners,
(3) eval/reproducibility researchers, (4) Kaggle/HFE community, (5) MoE-serving/infra.
Primary hype axes: consumer-hardware × frontier-benchmark; the t=0 myth; quant-neutral result;
grader-as-floor; reproducibility artifacts.
