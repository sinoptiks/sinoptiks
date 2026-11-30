# LinkedIn — long (paste-ready)

Google DeepMind launched "Humanity's First Exam" (HFE) — 544 prompts that ask not whether a model *can*
answer an easy question, but whether it does so **every time**. Everyone runs frontier models on it. We ran a
48-prompt text subset on a single RTX 3090: one MoE in two 4-bit quantizations, 6 rollouts each, 576
generations. Four things worth your time:

1. **The two 4-bit quants are equivalent within ±5 pp.** IQ4_XS 37.5%, Q4_K_XL 38.5%. Paired McNemar
   p = 0.711; with the **48 tasks** as the independent unit the cluster-bootstrap CI is −5.2…+3.1 pp, and a
   TOST (90% CI −4.6…+2.5 pp, inside ±5) **establishes equivalence within ±5 pp**. Pick your 4-bit by VRAM and
   tokens/sec — but this is equivalence between these two schemes, not "quantization is harmless."

2. **"Temperature 0 = deterministic" is a myth.** Same seed, same prompt, greedy decoding: identical answer
   *text* on only 15% of tasks across 6 runs — the same for both quants. That's inference-stack
   non-determinism (batching, paged-KV cache, reduction order); MoE routing is our best explanation, not
   something we isolated.

3. **The grader is a floor too.** A whole category auto-scored 0% — a hand-audit showed mostly
   verbose-but-correct answers a near-literal matcher couldn't match. We built a smarter recoverer and deleted
   it (imprecise both directions). DeepMind validated *their* judge to a ~3% false-negative rate; ours is
   simpler, so we publish the floor and audit the 0%s.

4. **The fix is a band of retries + a verifier — not more bits.** pass@6 48% vs pass^6 27–29%. But 52% of
   tasks (25/48) were never solved in 6 tries: retries can't touch those, and the ~20% borderline band only
   helps if you can *detect* the right sample.

Context, not a rank: DeepMind's paper (Table 4) puts family pass⁴ from 18.6% to 92.4% across 18 frontier
models; our 12-family, 6-rollout, auto-scored subset isn't on that ruler. Everything is public — 576 raw
rollouts, the deterministic scorer, the rejected recovery scorer, and a CPU notebook that reproduces every
number. CC BY 4.0.

☕ buymeacoffee.com/sinoptiks → electricity, weekends, and the time to run every A/B twice.

Article + data: link in the first comment.
#LLM #Quantization #ModelEvaluation #HumanitysFirstExam #LocalLLM #Reliability #MoE #llamacpp
