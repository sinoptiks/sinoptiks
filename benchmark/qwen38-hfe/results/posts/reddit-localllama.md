# Reddit — r/LocalLLaMA (paste-ready)

**Title:** I ran DeepMind's new "Humanity's First Exam" on one RTX 3090 across two 4-bit quants: the quants were indistinguishable at our n, and temperature 0 wasn't deterministic

TL;DR: same Qwen3.8 MoE, UD-IQ4_XS vs UD-Q4_K_XL, 48 text tasks from DeepMind's HFE public split, n=6 rollouts at temp 0 = 576 generations. The two quants are indistinguishable (McNemar p=0.711), and greedy decoding gave the *same answer text* on only 15% of tasks across 6 identical runs. Full data + a CPU notebook that reproduces every number: repo link below. CC BY 4.0.

Setup
- Model: Qwen3.8-Flash-Next (MoE), Unsloth Dynamic quants IQ4_XS and Q4_K_XL, llama.cpp-family runtime, single RTX 3090 24 GB. Not affiliated with DeepMind; this is a community eval of their public HFE text subset.
- Suite: 48 text-only tasks (12 perturbation families, 10 categories), multimodal excluded.
- n=6, temp 0, seeds 2000–2005, deterministic scorer applied identically to both arms.

Results
- Accuracy: IQ4_XS 37.5% [Wilson 32.1–43.2], Q4_K_XL 38.5% [33.1–44.3]. Paired McNemar discordant 13/16, p=0.711. Treating the **48 tasks** as the independent unit (not the 288 correlated rollouts), the cluster-bootstrap task-level CI on A−B is **−5.2…+3.1 pp**; a TOST (90% CI −4.6…+2.5 pp ⊂ ±5) establishes **equivalence within ±5 pp** (not ±4) — equivalent to 5 points, which says nothing about quantization in general. Per-family deltas are symmetric around zero — ±10% swings are noise.
- Non-determinism at temp 0: only 15% of tasks (7/48) produced identical text on all 6 rollouts; consistent-by-correctness 79–81%. Same for both quants → it's MoE routing + backend numerics, not the weights. Matches "Non-Determinism of 'Deterministic' LLM Settings" (arXiv:2408.04667) and backend-variance work (arXiv:2605.19537).
- Grader-as-floor: one category auto-scored 0/0; hand-audit showed it was verbose-but-correct answers failing a near-literal scorer. I tried a smarter recovery scorer and rejected it (recovered ~104, wrongly demoted ~41; imprecise both directions). The published accuracy is a conservative floor.
- CoT length: between the two 4-bit quants the token ratio was flat (B/A ≈ 1.00–1.03) — the "quantization inflates reasoning" effect (arXiv:2606.25519) is quant-vs-full-precision, not among 4-bit.
- Reliability: pass@6 = 48%, pass^6 = 27–29%. But 52% of tasks (25/48) were never solved in 6 rollouts — retries can't touch those. The gap only lives in the ~20% borderline band (mixed 6-run tasks), and turning pass@6 into wins needs a verifier to pick the right sample.

Takeaways for us
- Choose your GGUF quant by VRAM and tok/s, not by quality anxiety between 4-bit families.
- Don't trust temp 0 determinism; if it matters, run k samples and vote.
- Report pass^k / run-to-run agreement next to accuracy.

Caveats: 12 text families only, one runtime, single run per arm, auto-score is a floor, family-level numbers are small-n.

Repo (data, scorer, the rejected scorer, kernel): https://github.com/sinoptiks/sinoptiks/tree/main/benchmark/qwen38-hfe
Data mirror: https://www.kaggle.com/datasets/oleksandrkyrychenko/qwen38-hfe
☕ If it saved you a wasted evening: https://www.buymeacoffee.com/sinoptiks (goes to GPU time and weekends).
Numbers I'll try to answer questions on. Where did I mess up the methodology?
