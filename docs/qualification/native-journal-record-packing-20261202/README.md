# Native journal record packing — component evidence

This patch changes one native source leaf, `cold_qualification_driver.hepta`, and its development author. It has not yet qualified a whole cold replay or a distribution. The common candidate must regenerate the source contracts and native preparation, run the unchanged 180-second cold gate with its 3-second cleanup, and derive its delivery from that exact source.

## Behavior

Each original plan node still executes independently and produces its full logical journal record. A node's 64-byte header and arguments/payload share one existing lossless chunk when their combined size is at most 16,384 bytes. A non-process result joins that same chunk only when the complete record fits; it is read from the actual immutable result fd using the original short-read, EINTR and failure protocol. Process-result partitioning and every independent child execution remain unchanged. Larger prefixes/results retain the original path. No result or execution is cached.

The new private staging range is [3162112,3178496). The admitted original argument/payload extent ends at 3146752; the codec dictionary starts at 3276800. All copies are disjoint and within the original 4 MiB workspace. Successful logical bytes are unchanged; physical chunk boundaries and physical receipt hashes change. If the result read fails, the new small-record path refuses before writing its partial header. Such incomplete evidence cannot produce a success receipt.

## Exact native component evidence

Retained source fixture: `9a6f72e9eae278e6f04793a0cb772c1c375ee8e1`. Four pinned original native seed programs constructed both policies and their packers; the target/successor compiler was not used. The SHA companion remains the original four-round image `00fe20f3a3a23b619d4107c780e17e7c6fbfdbb499f4c76fccbbf4c8817a7991`.

The actual V3 experiment on ROG succeeded with process exit 0, durable complete stdout and no stderr. Report SHA-256: `59bc58f9d08fa61ace835878afa6fcba6b1a1441f2c4705e255686a83efa4106`; native construction record: `a6bfc01c3d4d6d799490722cc2df01fc6f609cc918d033a72e14299eb95dadd3`. The checked-in JSON files preserve those exact report bytes.

- 13 retained native pre-encode collision, stale-index, physical-corruption, digest, short-read, EINTR and error controls passed.
- 12 new native staging/size/callback controls passed, including the exact 16,384-byte boundary, one byte beyond it, empty result, short reads, EINTR, EOF, read error, over-reporting and the unchanged process-result path. Input/output/workspace and staging-adjacent canaries were checked.
- Every complete decoded logical journal was compared byte for byte for all six finite plan groups. The maximum 128-argument plan and an actual original compare refusal (exit 1, no success receipt) were included.
- No complete cold or total-distribution speedup is inferred from these finite component trials. All timing samples and slower cases are retained.

| Group | Original median ms | Candidate median ms |
| --- | ---: | ---: |
| boundaries | 31.745184 | 30.435274 |
| small-unique | 75.966382 | 60.129467 |
| small-repeat | 79.986541 | 62.991391 |
| mixed-large | 27.620767 | 29.117930 |
| maximum-argument-count | 8.576463 | 10.202259 |
| expected-refusal | 4.386482 | 4.260764 |

Candidate native source SHA-256: `cacaf537fa0537df264a2a59f79304c4b83f15b935a2e7d33e762afb8dfae3f4`; policy SHA-256: `a0cb98d4cf7db3f4006293e5b7d7ef008a9d6f19813564aa8da43968fed1e9a4`; executable SHA-256: `648f27201d79db605d1a26c7c6fdc9b228ccdebd87b7c869b9121a58b1db62d3`.

## Reproduction

Run `tools/qualify_hia_cold_journal_records.py --source /absolute/path/to/clean-9a --candidate-source /absolute/path/to/this-candidate --output /absolute/new/output` with the repository on the Python module path. The default constructs the unchanged SHA companion from the four original native roots. An explicitly supplied `--sha-flat` is accepted only at the exact retained SHA above. This observer uses the original source fixture to author and independently construct both compared native drivers; it never substitutes for the full cold gate.

## Discarded SHA experiment

The separate four/eight/sixteen-round SHA experiment is retained in `discarded-sha-grouping.json`. Both expanded implementations passed the finite native equivalence/refusal controls, but the eight-round median improved only about 1.8% and sixteen rounds were slower. Neither expansion is included in this patch.
