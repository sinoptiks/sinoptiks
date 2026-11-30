# LinkedIn post (EN) — paste-ready

The quant wasn't the problem. Even at temperature 0, the model changed its wording on 85% of tasks.

I ran Google DeepMind's new "Humanity's First Exam" (HFE) — which asks not whether a model *can* solve an
easy task, but whether it does so **every time** — on a single RTX 3090. One 4-bit MoE, two quantizations,
48 text tasks from the official public split, 576 generations.

→ IQ4_XS vs Q4_K_XL: 37.5% vs 38.5%. With the **48 tasks** as the independent unit (not the 288 rollouts),
the task-level CI for the difference is **−5.2…+3.1 pp**. A TOST (90% CI −4.6…+2.5 pp, inside ±5) puts us
**equivalent within ±5 pp** — though that says nothing about quantization in general, only these two 4-bit
schemes.

→ At temperature 0 the answer **text** changed on ~85% of tasks, but **correctness** flipped on only ~20%.
Text churn ≠ correctness churn.

→ **~52% of tasks (25/48, both arms)** were never solved in 6 tries. Retries can't fix those — and where they
help, you need a **verifier** to pick the right sample.

Caveats: 48 text tasks, one backend, no BF16/Q8 baseline, greedy decoding (DeepMind score at default
decoding, so their floor is mostly sampling; mine isolates an extra, backend-only source).

Full write-up, raw rollouts and a CPU notebook that reproduces every number — **link in the first comment**.
CC BY 4.0. If a number here saved you a wasted evening, the coffee (buymeacoffee.com/sinoptiks) goes straight
into GPU time and weekends to run every A/B twice.

#LocalLLM #Quantization #LLMEvaluation #llamacpp #MoE

---
**First comment (links live here, not in the post body):**
Full write-up, raw data, reproducible notebook (CC BY 4.0):
https://github.com/sinoptiks/sinoptiks/blob/main/benchmark/qwen38-hfe/results/ARTICLE.md
Data mirror: https://www.kaggle.com/datasets/oleksandrkyrychenko/qwen38-hfe
