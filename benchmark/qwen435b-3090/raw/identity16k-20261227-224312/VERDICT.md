# ≥16K byte-identity check — tuned (`auto:32768`) vs baseline (`4096`)

- temp 0, seed 42, max_tokens 1536; prompts: 3 × deterministic ~26K-token cold files (fixed rng seed 20261227)
- target prompt_tokens ≥ 16384

| pair | prompt_tokens A/B | sha A | sha B | verdict |
|---|---|---|---|---|
| 1 | 26162/26162 | 0f20016c3fcbe2a2 | c47293b61ab5547a | DIFF |
| 2 | 26297/26297 | 425f2de6f1d46610 | 4d5a0028bf80f8ce | DIFF |
| 3 | 26338/26338 | 9dcd6ca256d80e6e | cc98ae57174d5077 | DIFF |

**FAIL** — see rows; compare A-*.json vs B-*.json before touching the article.
