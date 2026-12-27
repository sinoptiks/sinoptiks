# AUDIT.md — verification trail for this report

*Why this file exists:* the raw artifact set is **not published** (engine logs and captures contain host-specific paths and identifiers). This page is the audit trail instead: what was measured, which artifact backs each claim, hashes of every retained file, exact recipes to re-derive the headline results, and the full record of both external audit rounds — including where the auditors were wrong.

## 1. Claims ledger

| # | Published claim | Backing artifact (retained locally) | Status |
|---|---|---|---|
| 1 | Resident MoE: all 10 240 experts pinned (16.25 GiB VRAM) | engine journal: `journalctl -u strata@qwen435b --no-pager \| grep 'expert cache'` → `filling the GPU's expert cache (10240 experts, 16.25 GiB of VRAM)` on every successful start | certified (engine-reported) |
| 2 | Streaming ceiling 2550–2797 t/s (two engines, four packs) | chonk.cpp campaign CSVs (prior article) + `nemochonk-full-calibration-20261226-214449/master.log` | observed, not a bus measurement |
| 3 | Qwen4 baseline 6708 t/s (16K bench), 218.1 t/s battery median | standard bench (live capture, JSON not retained — disclosed); battery `qwen435b_battery_articleparams_20261227_114905.json` | certified with retention note |
| 4 | Tuned +11.6–20.6% prefill, decode flat | calibration dir `qwen435b-calibration-20261227/` (856K, 58 files), battery pair | certified |
| 5 | Battery answers 21/21 byte-identical tuned vs baseline, finals **and** reasoning, matched params | `qwen435b_battery_articleparams_20261227_114905.json` ↔ `qwen435b_battery_postcal.json` | certified (recipe 3A) |
| 6 | At ~26K prompts: byte-divergence past a 5–18% shared prefix, same conclusions 3/3 | `identity16k-20261227-224312/` (A/B responses, VERDICT.md FAIL, engine logs, prompts) | certified, single-run pilot |
| 7 | Greedy decode deterministic across restarts | same dir: two phase-A restarts → reasoning prefix 1392/1392 identical; battery 7/7 tasks stable across ×3 reps | certified (recipe 3B) |
| 8 | Depth probes land ±0.2% (max 0.16%); CPT trap documented | depth CSVs incl. trap-evidence first run | certified (recipe 3F) |
| 9 | Drafter = engine suffix/prompt-lookup (no MTP layer) | Strata repo `docs/DETAILS.md` (line ~148) + engine cmdline `--spec 2` | certified |
| 10 | 80–90% cloud-token saving | billing observations | **estimate, not a controlled A/B** |

## 2. Audit history — what each round found, and who was wrong

**Round 1 (pre-publication).** Accepted: ceiling is "observed", not a bus law; 1.98× at 90% depth; baseline decode 218.1; byte-identity over-scoped (battery prompts fit the old chunk — this produced the 26K test); injection can travel via plans; `--spec 2` = prompt-lookup, not MTP; campaign spans 22–27 Dec. *Rejected by evidence:* residency doubt — the auditor's "31 GB does not fit" missed that the engine pins all experts in VRAM (journal quote, claim 1).

**Round 2 (post-first-raw-upload).** The auditor computed 6/21 battery matches from the published raw and concluded identity was refuted. *Fact:* the published baseline was the day's first exploration run (`effort: xhigh` request shaping — bare-JSON vs fenced-JSON is an effort signature); the A/B pair, matched on params, is 21/21 finals + 21/21 reasoning (recipe 3A settles it in four lines). *Also accepted from round 2:* the 26K test was 3 prompts × 1 run (pilot, wording fixed); determinism control was then shown from existing artifacts (claim 7) and the script was upgraded to ×2 reps with an A-vs-A verdict column.

**Post-audit internal catches.** (a) The published raw baseline was the wrong file for the A/B — the mispairing itself. (b) A private drafting section had leaked into the published appendix — removed, commit `1cf02bc`. (c) `raw/` was then withdrawn from publication entirely (host paths inside logs); this manifest replaces it so verification never depends on trusting us.

## 3. Verification recipes

**3A — Battery identity (claim 5):**
```python
import json
b=json.load(open("qwen435b_battery_articleparams_20261227_114905.json"))
t=json.load(open("qwen435b_battery_postcal.json"))
bk={(r["id"],r["rep"]):r for r in b["results"]}; tk={(r["id"],r["rep"]):r for r in t["results"]}
print(sum(bk[k]["text"]==tk[k]["text"] for k in bk),
      sum(bk[k]["reasoning"]==tk[k]["reasoning"] for k in bk))   # expect: 21 21
```
Check `effort` fields: both files `null` (matched params). `qwen435b_battery_20261227_114817.json` has `effort:"xhigh"` — explicitly **not** the A/B baseline; comparing it with the tuned run yields the 6/21 that misled round 2.

**3B — Determinism (claim 7):** per-file: group by `id` → all three reps share identical `text` and `reasoning` (7/7, both files). Cross-restart: `identity16k-20261227-223948/A-1.json` (cap 512, restart 1) and `identity16k-20261227-224312/A-1.json` (cap 1536, restart 2): the shorter `choices[0].message.reasoning_content` is an exact prefix of the longer over all 1392 characters.

**3C — 26K identity re-run (claim 6):** `bash run_identity_16k.sh` — regenerates the identical 3 prompts (fixed rng seed 20261227), runs baseline and tuned phases with the payload pinned, ×2 reps, prints determinism + identity verdict (~12 min, needs the qwen435b service).

**3D — Journal residency (claim 1):** `journalctl -u strata@qwen435b --no-pager | grep 'expert cache'`.

**3F — Depth tables (claim 8):** CSV columns `frac,target,pn,...`; in `qwen435b_depth_fixed_20261227_115736.csv` the landed token count `pn` matches `target` within 0.16%; in the trap file `qwen435b_depth_20261227_115257.csv` every probe lands ~10% short — the chars-per-token calibration error, kept deliberately as evidence.

## 4. Manifest of retained raw artifacts (sha256)

Local `~/Documents/muse-bench/`; available on request — engine logs contain host paths, which is why the set is not uploaded. Verify any file against these hashes; request individual files by name.

```text
abd72dae7b4421d5a7165ddf10c5840488b595d4bfacf11f48789590fdede98b  qwen435b_battery_articleparams_20261227_114905.json
0b08cd421f8848beacf2d7e22603cb02a013287de64c726fbd3000b0505e7a06  qwen435b_battery_postcal.json
10a3595593185ab7f22efb24b2aa4006852441f21c159cff8e784e12ddf89633  qwen435b_battery_20261227_114817.json
8e93593a196458ad772a589c3510b25af1f65f97335e6a372427ee7ecb0fe2f8  qwen435b_depth_fixed_20261227_115736.csv
6ac278c61e4024aa889a9ab7c66726fcb9b3ecce52eedf904b890414bfaf7cc6  qwen435b_depth_tuned_20261227.csv
101025751961e8a03d1add65f484c8f8e3c0ab89bdc416cd023fc0506b0eadb5  qwen435b_depth_20261227_115257.csv
fabe1af4f657b4afc7b1d160f453e6177f37bb20eca0003519a2b53cee3907b9  qwen435b_depth_recheck_20261227.csv
273c452cf6fe655c62202bbc6b69564eee460130a8f8c2fbf481fe1108e1c00a  run_identity_16k.sh
0c348615953d10010b582e48b9d46e3015c6a860ed87f3da84489892a052d5e8  nemochonk-full-calibration-20261226-214449/master.log
97b77fa1dbf8083c17a912446f10b055870fc8098a3df23168a422d9204fa01a  identity16k-20261227-224312/A-1.json
addd1e32d3091fd5f5895cc7045b54202750407cfa67fad9d53219879cdc3c8d  identity16k-20261227-224312/A-2.json
234d584c5d9944d9cf4c256821058feb549327fbc7497c98da0d87e553e0ee1e  identity16k-20261227-224312/A-3.json
10e3d269e4e4520777a651ecf3a8cc2286a56a42fa39271f8e681c48fe1668ed  identity16k-20261227-224312/B-1.json
3b7c06c9eab5f353d53121850f8a2900bbb06fa3451d87e029eaad7118d01581  identity16k-20261227-224312/B-2.json
bbfbedd48b72614a2d4f644960c2713a96b64252195f19f97c9113de3a9128c4  identity16k-20261227-224312/B-3.json
19f3a9368e803f46c3ce2a36dad1b5d2d6ad8fcc3bb67abd5c5a30e03290d513  identity16k-20261227-224312/VERDICT.md
1bb3b2d3bb1777d264a024f39ec4b75d6a9c2a18484adc9ecd226ed2f82440e1  identity16k-20261227-224312/engine-A.log
895d0ac9683392a295c130900a33558d65de493ff0a91edbaafb7077d789a120  identity16k-20261227-224312/engine-B.log
0eb8d767193602096addbaccd55fffda722b5774eab66a3fc780815d4de843f3  identity16k-20261227-224312/gen.log
6c07efb2671d756e5cbecaae260cbf9af80556e3ec8b7f738402ed215b03079c  identity16k-20261227-224312/prompt-1.txt
4b251e1efa58391d74de01bac05970877ae04f65d4a174d2ea65d3a4bbc8fc82  identity16k-20261227-224312/prompt-2.txt
a41cfa95cb956a0f911862d24e21c9053a7e3e52754384e41adafeabf066e19a  identity16k-20261227-224312/prompt-3.txt
a72a26eb74d912f5ba0bd328372627ff6bbd3cd9a8e76565f24a68e4f4347536  identity16k-20261227-224312/runs.log
f87c135ec366ddb955af7d9c18fe5fe5c5dafb3361830f6f4044d8da8c15993c  identity16k-20261227-224312/verdict.json
4f007e1dd8cbd5e2330d81e475b66e262a627140437acd384cc6ea2d99987b2e  identity16k-20261227-223948/A-1.json
```
