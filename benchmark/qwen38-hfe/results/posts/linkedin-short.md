# LinkedIn — short (paste-ready)

We ran DeepMind's new "Humanity's First Exam" on one RTX 3090 — same MoE, two 4-bit quants, 6 runs each,
576 generations.

→ The two 4-bit quants are **equivalent within ±5 pp**: 37.5% vs 38.5%; task-level CI −5.2…+3.1 pp, TOST
  (90% CI −4.6…+2.5 pp ⊂ ±5). Not "quantization is harmless" — just these two schemes.
→ Temperature 0 isn't deterministic: identical text on only 15% of tasks across 6 runs — but correctness
  flipped on just ~20%.
→ 52% of tasks were never solved in 6 tries; retries only help the ~20% borderline band, and only with a
  verifier.

The reliability floor is the inference stack, not the bit-width. Data + CPU-reproducible notebook (link in
comments), CC BY 4.0. ☕ buymeacoffee.com/sinoptiks

#LLM #Quantization #LocalLLM #HumanitysFirstExam #Reliability
