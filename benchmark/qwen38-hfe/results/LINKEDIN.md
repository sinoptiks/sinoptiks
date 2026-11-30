# LinkedIn post (EN) — paste-ready

I ran Google DeepMind's brand-new "Humanity's First Exam" (HFE) — the benchmark for whether a model gets simple questions right *every time* — on a single consumer RTX 3090. 576 generations, one Qwen3.8 MoE, two 4-bit quantizations. Three results that changed how I think about local models:

1. The quant is not why your agent is flaky.
IQ4_XS vs Q4_K_XL: 37.5% vs 38.5%. Paired McNemar p = 0.711. Statistically indistinguishable. Pick your 4-bit by VRAM and speed, not fear.

2. "Temperature 0 = deterministic" is a myth.
At t=0 the model gave a DIFFERENT answer on ~85% of tasks across 6 identical runs — same for both quants. MoE expert-routing + inference-backend numerics. That is the real source of the "reliability floor" DeepMind named. Fix it with retries (pass@k), not a bigger model.

3. The grader is a floor too.
A whole category scored 0% — and it was mostly the scorer failing verbose-but-correct answers, not the model. I built a "smart" auto-recoverer and threw it out: it lied in both directions. Auto-scores are a lower bound. Audit your 0%s.

Where does a 24 GB local model land vs frontier on HFE? Near the bottom of the band (frontier: 18.5%→90.7%). The two quants aren't separable at our sample size — which is the point: stop reading ±10% noise as signal.

Method: paired design (same tasks, same seeds), McNemar + Wilson CIs, pass@6/pass^6, run-to-run self-consistency. Everything is reproducible: raw outputs, deterministic scorer, the failed recovery attempt — CC BY 4.0. Dataset SHA-256 pinned.

The interesting variable in model reliability is not bits. It's sampling and the stack you serve on.

#LLM #Quantization #ModelEvaluation #HumanitysFirstExam #LocalLLM #Reliability #MoE #llamacpp #Unsloth

Full write-up (method, data, reproducible notebook):
https://github.com/sinoptiks/sinoptiks/blob/main/benchmark/qwen38-hfe/results/ARTICLE.md
Data mirror (CC BY 4.0) on Kaggle: https://www.kaggle.com/datasets/oleksandrkyrychenko/qwen38-hfe
