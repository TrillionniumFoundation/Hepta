# The first 17 retained native-call records: source provenance and a bounded lookup candidate

## Conclusion and scope

All 17 selected calls enter the ordinary selfhosting compiler. None is a measurement of the observer wrapper alone. The records total **15.825356878 seconds**, or **25.5577501543% of the retained paired native-call sum of 61.919992106 seconds**. Concurrent calls overlap: neither sum is whole-cold wall time, and no whole-cold speedup follows from these figures.

The exact source has a concrete linear function-name lookup cost. A checked speculative lookup of canonical `f<decimal>` names could reduce record probes substantially for the capacity and CLI inputs while preserving arbitrary names by falling back to the complete existing search. It is **not an implemented or qualified improvement**. The current compiler already contains **8188 of the permitted 8192 instructions**, 1502 of 1536 blocks and 127 of 128 functions. A straightforward added fast path does not fit the remaining four-instruction budget. Equivalent code compaction must be reviewed before implementation can be considered; the limits and qualification input workload must remain unchanged.

This review used existing small reports, receipt/header sidecars, exact Git source and plan objects, and four bounded source-text members from the already downloaded original ZIP. It ran no compiler, author, product, fixture or native task, did not decode another journal, made no remote request, and changed no product source. Frozen loader/proof-bridge work is outside this scope.

## Reproducible evidence

The exact source is Hepta commit `31d0243bb21602af401ed578d94c701997ed245c`, tree `e80c27bec20fd393387405ca3b206a6d8002feb4`.

The complete trace is `provenance-v2.json` (457332 bytes, SHA-256 `6f281d39d96ace571ffa1b018438b96932183981cfd0be7d6ee13d3890f2e21e`). It contains all 17 packet/source/image paths, original operation indices and labels, original equality witnesses, source pins, full selected-plan dynamic-handle checks, source statistics and boundaries on each inference. `trace-top17-readonly-v2.py` produced it with a captured zero exit code.

The retained v1 `provenance.json` (456934 bytes, SHA-256 `60cf40ac59475a159f5a90e0f2617d96a8e4cc451956c1d1848c2e192ae143b4`) remains unchanged. Its instruction-line counter required indentation and spaces around `=` and therefore reported zero operations for the two compact capacity source bodies. V2 corrects that text counter to count their **7512 instructions** each. The compiler still counts 8188 instructions. All timings, call occurrences, linear probe counts, 17 provenance chains and input pins are unchanged. The text counter is not a substitute for Core admission.

Principal existing inputs:

| Input | SHA-256 |
|---|---|
| `native-call-static-review-priorities.json` | `5ddd272f996f2aad0603f7ee67504d9bdc7965fc4f1ca90259441886c0766342` |
| `observer-call-header-rows.jsonl.gz` | `3ee467bb73d5d739719f69ce5a1e8058ec52d33fad16f40e873427ed64ef1560` |
| `op5-receipt-prefixes.jsonl.gz` | `9d93ef78598b3bda1927cbb6b2eb82ad3c1fd68c39c261b23d6f3e73bf38fa79` |
| `op5-by-actual-tool-identity.json` | `953401dbf661a4363452f9f5eb8e03af11fa10420f2abcc48e307d8ac6a4ebe1` |
| `7ae-original-import-bindings.json` | `7222018efce5605252805b2c4fdbab593979b4ad983220c014fa975193f10ee4` |

The original ZIP is 366590955 bytes, with previously established whole-file SHA-256 `c35af2ea1018b84f5a85ed4b13e0ac14368cc6027dd60a85464f837db7083292`. This task did not rehash the entire ZIP. It read only 2539752 bytes of source text: original and modified compiler source, and the corresponding two renamed compiler sources. All four member CRCs and full SHA-256 values match the retained actual binding map. Source pools and plans were read from local exact Git objects with lazy fetching disabled. Unpacked capacity fixture source files are not present at the exact commit; their checked-in source-pool slices were checked against both the whole pool SHA and the original passed slice SHA assertions.

The original 7ae cold run remains a deadline failure. All seven relevant phase journals were already completely decoded with zero recorded failures: base 3394 nodes, each capacity phase 591, original CLI 988, modified CLI 836, and each names phase 19314. This task relies on those retained findings and does not upgrade them to whole-cold PASS. The original large reader's terminal exit code was not retained; its completed report and the subsequent independent binding checks remain the available evidence.

## The selected 17 records

Times below are the observer's nested call elapsed field, measured around its call into the actual flat image. The returned value `4294967294` is the compiler's expected `NO_SPACE` result for these controls.

| Rank | Phase | Original op5 node | Exact label | Call ns | Return | Source bytes |
|---:|---|---:|---|---:|---:|---:|
| 1 | modified-capacity | 519 | modified-capacity-nodes-1-0 | 1392207678 | 4294967294 | 910063 |
| 2 | original-names | 19064 | original:names-alpha-R1 | 1320250323 | 641344 | 794916 |
| 3 | original-names | 19100 | original:names-alpha-R2 | 1317274229 | 641344 | 794916 |
| 4 | original-capacity | 519 | original-capacity-nodes-1-0 | 1205899112 | 4294967294 | 910063 |
| 5 | modified-capacity | 435 | modified-capacity-nodes-0-0 | 1023213769 | 4294967294 | 910057 |
| 6 | original-capacity | 435 | original-capacity-nodes-0-0 | 999718066 | 4294967294 | 910057 |
| 7 | original-names | 19151 | original:names-alpha-E1 | 865547163 | 641834 | 794921 |
| 8 | original-cli | 27 | original:CLI-E1 | 857228773 | 641834 | 474965 |
| 9 | modified-cli | 777 | modified:CLI-output-capacity-flat | 850531165 | 4294967294 | 571398 |
| 10 | modified-cli | 673 | modified:CLI-retained-original-capacity-build | 807793776 | 930331 | 463854 |
| 11 | modified-names | 19248 | modified:names-module-R1 | 779496006 | 641344 | 474969 |
| 12 | original-cli | 929 | original:CLI-output-capacity-flat | 773517722 | 4294967294 | 571398 |
| 13 | modified-names | 19100 | modified:names-alpha-R2 | 752591649 | 641344 | 794916 |
| 14 | modified-names | 19064 | modified:names-alpha-R1 | 749659461 | 641344 | 794916 |
| 15 | modified-names | 19151 | modified:names-alpha-E1 | 749103174 | 641834 | 794921 |
| 16 | original-names | 19248 | original:names-module-R1 | 691919038 | 641344 | 474969 |
| 17 | original-names | 19284 | original:names-module-R2 | 689405774 | 641344 | 474969 |

Capacity contributes 4.621038625 seconds of the selected call sum; names contributes 7.915246817 seconds; CLI contributes 3.289071436 seconds. These groupings do not identify which internal compiler function consumed the measured time.

## Actual images, generation chain and entry

Every selected packet has `HIAOBS02`, a 56-byte header, a 641344-byte flat image and a 1 MiB workspace. Source length, capacity and workspace fill are traced through the complete original plan's handle lifetimes. Retained QRR stdout length equals `24 + source length + output capacity + workspace length`; receipt mode, length and actual stdout offset were checked before interpreting the 24-byte `HIAOBR02` header. No fixed-offset assumption replaces those checks.

The observer wrapper is the same actual 1107-byte image in all selected domains, SHA-256 `830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30`. It is only the caller. The target is separately traced:

| Actual target | Bytes | SHA-256 |
|---|---:|---|
| Original-domain B3 | 641344 | `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9` |
| Modified-domain M3 | 641344 | `4d83281194cd33ccfe047576e2475576dc277d7f1b6280f0aca285bfa2368228` |

Fourteen records import that target directly. Three use a previous compilation result: original and modified alpha-R2 use image node 19085, tied to the respective imported compiler by original equality node 19092; original module-R2 uses image node 19269, tied by equality node 19276. Those equal-byte assertions succeeded in their original complete zero-failure phase domains. The intermediate stdout is equality-bound; this task did not freshly read or hash it.

The complete base generation chain is retained in `original_base_generation_records`: source assembly node 2, independent projection node 15, factory B0 node 25, and B0 publication node 33. Observer/check/publication chains produce B1 at node 71, B2 at 107 and B3 at 143; nodes 145 and 146 require B1=B2=B3, including the nonzero-workspace successor. Modified-source chains publish M1 at 195, M2 at 231 and M3 at 267. The original controls require M1!=M2 at 269, M2=M3 at 270 and B3!=M3 at 271. All dependencies are before the selected phases' compiler imports.

The ordinary flat entry at offset zero calls function index zero. Source-order numbering in the exact compiler author maps it to HIA `f0`, author function **`compile(source:readbuf, output:mutbuf, workspace:mutbuf) -> u32`**. The helper chain of interest is `compile` → `parse_function`/`parse_block` → `instruction` → `read_function_name` (`f114`) → `lookup_identifier` (`f113`) → `same_identifier` (`f112`) and `get` (`f37`). The full 127-function source-order map is preserved in the JSON.

## What these calls actually compile

### Capacity: full structural admission followed by expected refusal

The two retained source bodies contain 17 functions, 797 blocks and 7512 instructions. They have 7507 calls to final function `f16`. In the structural limit fixture, the first block of `f1` has 507 such calls; first blocks of `f2` through `f15` have 500 each. Each nonterminal CFG block passes sixteen arguments to a forward successor. The allocation-effect variant changes the Core node accounting while compensating another instruction so both selected fixtures reach exactly 262144 Core nodes.

They intentionally have output capacity 32 and fill byte 167. The expected result is `NO_SPACE`, with workspace word 248 equal to 262144 and error word 40 equal to zero. Their neighboring +1-node cases must still reject at 262145 with error 58. Returning `NO_SPACE` before full validation would change these controls' meaning. A valid improvement must make the existing work cheaper, not skip the input or structural checks.

### Names: arbitrary identifiers, fixed points and output forms

Six records compile 794916-byte renamed compiler sources (or their module-renamed ELF forms), with semantic function names rather than `f0...f126`. These have the same 127 functions, 1502 blocks, 8188 instructions and 1868 call sites as the canonical compiler. Their current call-name lookup still traverses the function table. A canonical numeric shortcut would have **zero hits** for these six records; its guard overhead must be included in any later measurement.

The three module records keep canonical function names and replace only the module token. Exact utility mode 1 validates its request, copies the first-line prefix, inserts the replacement module name, then copies the unchanged newline and remaining body. The retained producer QRR length agrees with that transformation. Its complete dynamic stdout digest is not retained, so the report uses the retained original body for structural statistics without inventing a transformed-output digest.

### CLI: high call count and real output-capacity boundaries

The retained eight-argument source is 463854 bytes and returns 930331 output bytes. The twelve-argument source is 571398 bytes and returns expected `NO_SPACE` with the original output bound. Both have 121 functions and 7141 function-call occurrences: one call from `f0` to `f1`, plus 60 calls in each of functions `f1` through `f119` to final function `f120`. Reducing the number of arguments, calls, functions or inputs would reduce qualification coverage and is not this candidate.

The remaining CLI-E1 record compiles the normal compiler body with executable module spelling. It performs compiler construction rather than running the large generated call program.

## Why name lookup is a concrete algorithmic candidate

Exact `tools/hia_selfhost_names.py` stores function name records at `FBASE + f*FSTRIDE + 240`, where `FBASE=4096`, `FSTRIDE=320`, and `f` is the source-order function index. Each record contains source offset, length and hash. `lookup_identifier` reads the target hash once, then scans every earlier record until both hash and full-byte name match. It returns `count` for a miss. The same helper is used for another table of block names; any change must respect that separate use.

For one complete source call-resolution traversal, excluding parser costs, byte comparisons, other passes and possible CFG replay:

| Source body | Call sites | Existing record probes | Checked-slot probes on these exact names | Fewer record probes |
|---|---:|---:|---:|---:|
| Capacity exact-limit source | 7507 | 127619 | 7507 | 120112 |
| CLI eight-/twelve-argument source | 7141 | 863942 | 7141 | 856801 |
| Canonical compiler | 1868 | 77997 | 1868 | 76129 |
| Renamed compiler | 1868 | 77997 | 77997 | 0 |

The CLI count is exact at this scope: `7140*121 + 1*2 = 863942`. The capacity count is `7507*17 = 127619`. These are source-level operation counts, not a sampled CPU profile or a measured performance ratio.

The compiler first discovers all signatures/names with workspace flag 432 set, then performs a complete semantic pass, a sizing pass and an output pass. Name references are skipped only in the initial discovery. Accepted outputs therefore have at least three complete reference-resolution traversals; expected `NO_SPACE` cases reach at least the semantic and sizing traversals. `check_graph` reparses only blocks not already checked, so it must not be counted as a uniform additional pass. This review does not multiply the table into a wall-time claim.

## Conservative canonical-name candidate: semantic conditions

The candidate should attempt a direct record only after existing identifier validation, and only for the function-name table or its explicit function-reference call site. It must preserve the following conditions:

1. Keep the existing `count==0` early return before any target-hash, source or table reads.
2. Try only lengths two through four, prefix `f`, and a canonical decimal suffix: `0` alone or a nonzero first digit followed by decimal digits. At most three digits bounds arithmetic to 999. Noncanonical names such as `f01` remain distinct valid names handled by the original scan.
3. Require the parsed index to be less than `count` before accessing a record. The existing function limit bounds `count` by 128.
4. Read the candidate slot's stored hash and compare it to the existing target hash; then call the existing full length-and-byte `same_identifier`. Only that exact match permits returning the index.
5. Every unsupported shape, out-of-range guess, reordered name or failed hash/byte comparison falls through to the unchanged full scan. The prefix and number never establish identity by themselves.
6. Do not write workspace, advance tokens, call `fail`, mutate the table, change argument/effect/loan checks or introduce a new workspace allocation.

The supporting invariant is that all records before `count` are initialized and unique. Discovery validates a new name against the already initialized prefix before insertion. A verified candidate slot is therefore the unique match the original search would return. A duplicate `f0` declaration still finds index zero and fails; a name `f7` stored in slot zero fails the guessed-slot check and is found by the unchanged scan; an arbitrary valid `f999` still resolves through fallback if defined in another slot. Forward references remain valid because all function signatures/names are discovered before reference resolution. Reserved-name, malformed-name and hash-collision behavior is retained because those checks precede or are included in the proposed direct-slot validation.

The candidate adds no buffer access on a count-zero path. On a nonzero path, identifier validation has already established the source slice. Candidate reads are at a bounded initialized function slot. `same_identifier` only reads state and compares actual bytes. This is the intended local equivalence argument, not a newly checked formal proof or a passed native experiment.

## Required controls and remaining blocker

Existing controls that must remain include `equal-hash-distinct-functions` (`aaB` and `aba`), named pairs including `f01`, long names of length 128, the 129-byte rejection, duplicate names, missing exact prefix, reserved names, the named 128-function chain and forward returned-loan cases. The alpha R1/R2 and ELF controls, canonical module controls, dirty workspace, transactional output checks and capacity limits must also be retained.

A future candidate-specific check set should distinguish `f0`, `f00`, `f01`, `f127`, `f128`, `f999`, canonical-looking names stored out of numeric order, a guessed slot containing an equal-length different name, unknown names, duplicate canonical names, forward declarations, and the unchanged generic block-name path. These are prospective checks; no new test or product task was run here.

The immediate implementation blocker is **four remaining instruction slots**. Existing block-local constant/scalar-expression sharing and some CFG compaction are already present in the author. Existing generic `get` already uses checked `word_load`; claiming a new eight-byte-read replacement there would duplicate an applied optimization. Generic `put` retains sequential byte-prefix write/trap semantics and must not be replaced casually. A source-only follow-up is authorized to identify equivalent instruction/block reductions; no author, component A/B or whole-cold execution is authorized by this review.

No change to the 60 phases, 479882 planned nodes, 19 original/modified domains, independent observations, 180-second deadline, three-second cleanup allowance, input source workload or admission limits is part of this proposal. No measured hotspot attribution, implemented speedup, deadline fix or whole-cold PASS is claimed.
