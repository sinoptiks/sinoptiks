# LinkedIn post (EN) — paste-ready  (body has no markdown; first comment carries the links + coffee)

The quant wasn't the problem. Even at temperature 0, the model changed its wording on 85% of tasks.

I ran DeepMind's new "Humanity's First Exam" (HFE), which asks whether a model solves an easy task every time, on one RTX 3090. One 4-bit MoE, two quantizations, 48 text tasks, 576 generations.

→ IQ4_XS vs Q4_K_XL: 37.5% vs 38.5%. Task-level CI for the difference: −5.2…+3.1 pp. We can't tell them apart (a TOST at ±5 pp passes, margin chosen post hoc).

→ At t=0 the answer text changed on ~85% of tasks, but correctness flipped on only ~20% of tasks.

→ 52% of tasks (25/48) were never solved in 6 tries. Retries can't fix those; where they help, you need a verifier.

Caveats: 48 text tasks, one backend, no BF16/Q8 baseline, greedy decoding.

Write-up, raw rollouts, notebook (CC BY 4.0): first comment.

#LocalLLM #Quantization #LLMEvaluation #llamacpp #MoE

---
FIRST COMMENT (paste as the comment, not in the body):

Full write-up, raw data, reproducible notebook (CC BY 4.0):
https://github.com/sinoptiks/sinoptiks/blob/main/benchmark/qwen38-hfe/results/ARTICLE.md
Data mirror: https://www.kaggle.com/datasets/oleksandrkyrychenko/qwen38-hfe
☕ keep the 3090 spinning: https://www.buymeacoffee.com/sinoptiks
