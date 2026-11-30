# Related Work — verified against the arXiv API (2026-11-30)

Every id below was resolved via `export.arxiv.org/api/query?id_list=` (title match confirmed).
Grouped by which claim of ours it supports. Year = arXiv first submission.

## A. Quantization effects (our "the quant is not the problem" + "no CoT inflation between 4-bit")
- **2606.25519** — *Quantization Inflates Reasoning: Token Inflation as a Hidden Cost of Low-Bit Reasoning* (2026). The CoT Token Inflation Ratio (CTIR) result; we add the 4-bit-vs-4-bit null (our B/A = 1.00–1.03), i.e. the inflation tax is quant-vs-full-precision, not a cost of choosing among 4-bit schemes.
- **2601.14277** — *Which Quantization Should I Use? A Unified Evaluation of llama.cpp Quantization* (2026). Directly supports "pick your quant by VRAM/speed": llama.cpp-family quant comparison.
- **2606.03002** — *Perplexity Can Miss SAE Feature Damage Under Quantization* (2026). Blind spots in standard metrics → parallels our "the grader/perplexity floor misleads".
- **2505.23786** — *Mind the Gap: A Practical Attack on GGUF Quantization* (2025). Quantization is not neutral on capability/safety.
- **2610.19498** — *What You Sign Is Not What You Run: The Verifiability Gap in Quantized LLM Supply Chains* (2026). Reproducibility of a quantized artifact across runtimes.

## B. Inference non-determinism (our t=0 / "reliability floor is the backend" claim)
- **2408.04667** — *Non-Determinism of "Deterministic" LLM Settings* (2024). Core citation for t=0 non-determinism.
- **2407.10457** — *The Good, The Bad, and The Greedy: Evaluation of LLMs Should Not Ignore Non-Determinism* (2024). Sampling vs greedy; benchmark scores move with sampling.
- **2605.19537** — *The Silent Hyperparameter: Quantifying the Impact of Inference Backends on LLM Reproducibility* (2026). Backend choice shifts scores (up to ~16pp) — the mechanism behind our run-to-run flips.
- **2601.17768** — *LLM-42: Enabling Determinism in LLM Inference with Verified Speculation* (2026). One proposed fix; frames how hard determinism is.
- **2610.06255** — *LLM Non-Determinism in Deterministic Processes: A Controlled Variation Space* (2026). Systematic variation framing.
- **2603.11114** — *Task-Conditioned Routing Signatures in Sparse Mixture-of-Experts Transformers* (2026). MoE routing behavior — underlies a MoE model's instability.

## C. Graders, judges, scoring artifacts (our "the grader is a floor too")
- **2410.03492** — *Towards Reproducible LLM Evaluation: Quantifying Uncertainty in LLM Benchmark Scores* (2024). The Wilson/paired-uncertainty framing we use.
- **2606.26185** — *Necessary, Not Sufficient, and No Longer Available: Grader Non-Determinism* (2026). Graders are themselves non-deterministic.
- **2605.16023** — *Judge Circuits Explain Format-Induced Inconsistency in LLM-as-a-Judge* (2026). Format sensitivity → our verbose-but-correct false negatives.
- **2506.22316** — *Evaluating Scoring Bias in LLM-as-a-Judge* (2025). Scoring bias.
- **2411.15594** — *A Survey on LLM-as-a-Judge* (2024). Background on judge reliability.

## D. Reliability metrics & contamination (our pass@k / pass^k framing)
- **2510.08325** — *Beyond Pass@k: Breadth-Depth Metrics for Reasoning Boundaries* (2025). Pass@k limitations; supports reporting pass^k too.
- **2601.02970** — *Reliability-Aware Adaptive Self-Consistency for Efficient Sampling in LLM Reasoning* (2026). Sampling-to-vote cost — our "budget retries" takeaway.
- **2407.08716** — *A Taxonomy for Data Contamination in LLMs* (2024). Caveat when citing any public benchmark score.

Note: the "Humanity's First Exam" benchmark itself (Google DeepMind, 2026-11-24) is a blog/dataset
release (Kaggle: `deepmind`/HFE) rather than a numbered arXiv preprint at the time of writing; cite the
Kaggle benchmark page + DeepMind blog, not an arXiv id.
