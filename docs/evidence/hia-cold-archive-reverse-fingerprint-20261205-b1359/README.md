# A5: private sealed-journal fingerprint reuse

This source candidate reduces repeated FNV scans of an already validated physical range within one private sealed-journal lifetime. It does not claim that every hashing operation remains unchanged. Whole-journal SHA, the original sealed-copy admission, p500 deadline checks, both p505/p506 direct preads, reference headers, first decode, framing and final archive checks remain in the original path.

## Exact scope

The original 8192-entry table occupies bytes 3342336..3866623 of the existing 4 MiB workspace. Original forward-entry words at offsets +0, +8 and +16 remain fingerprint, physical offset plus one and encoded extent. A descriptor word uses +24. The previously unused +32..+63 half of each entry holds an offset-indexed reverse record. An additional word at 2368 records the actual private descriptor immediately after the original p24 table clear, following the existing seal, extent and SHA admission.

A reuse requires the same descriptor/lifecycle marker, an admitted extent within the same journal, and matching forward and reverse entries. Missing, collided or inconsistent records use the complete original fingerprint computation and original acceptance/refusal. A fresh p24 clears the whole original table, including both indexes. Descriptor-number reuse across lifetimes cannot retain an entry. The code continues to depend on the existing private-workspace and sealed-FD host assumptions.

The normal archive author gains one import and one outer composition. Its whole-byte inverse is the exact F4 author 0c5b5e3f3da1130d899061bd3070be40bdf36930. Before and after rewriting, the transform proves the complete original policy shape, including the existing A4 relation. Historical component controls project the exact earlier author; they do not certify the new optimization.

## Actual finite evidence

The first original episode, 1a24470719d-e37d-d676, returned FAILED/1 with complete output. Its unmodified F4 counterexample failed as intended: the repeated range performed two fingerprints where the candidate requirement expected one. The subsequent candidate suite encountered 13 MemoryError subtest errors under the fixed 256 MiB limit because cyclic 4 MiB Python test workspaces accumulated. This is retained in full.

The only correction between the two test versions is an import of gc and gc.collect() before allocating the next test workspace. The production transform and normal author were unchanged. Episode 1a244736866-e37d-d6c0 completed SUCCESS/0 with all 19 controls passing, zero skips, 1.209065286 seconds reported by the harness and 59804 KiB peak RSS. It did not reexecute the original F4 counterexample. Both original requests, full result/stdout and terminal receipts are preserved separately. Harness elapsed time excludes its own final serialization and exit; it is not a complete economic total.

The 19 controls cover descriptor/lifetime boundaries, both cache directions, collisions and fallback/refusal, zero fingerprints, extent bounds, invalid first chunks, the two unchanged pread requests, partial/EINTR/EOF/error transfers, visible and split headers, opaque thresholds, complete policy pin refusal and the whole normal-author inverse. They execute ordinary Python source projections; they do not execute HIA/native code or a provider.

The independent static reader initially used an incorrect count of eight locally available explicit inputs. Its actual failure metadata and original reader are retained. The corrected reader checks the exact seven local paths, all nine source pins, four embedded workflow Python blocks, the complete author/readback/test inverses and all 18 old A4 test method bodies. No production change was made for that reader correction.

## Normal author and limits

The candidate's sole parent is 82739ca1c0cd812801cc02066d1c4a3971043082, the reviewed diagnostic fix on D4 e730a4679dadbeacb78f6f651295a9bcc801d74a. Its three changes are retained intact. The new source-author workflow uses the normal archive author under 120+3 seconds and the original normal native-contract producer. The original 20-minute workflow, 53 preseed calls, 1910 sources, 1909 contract inputs, 60 phases, 479882 nodes, two phase workers, one archive worker and cold 180+3 seconds are unchanged. The normal producer, not a handwritten digest update, must generate the next contract.

At source freeze, no A5 .hepta product, source contract, native cold result, installed product or study qualification is claimed. F4's actual inner cold owner timed out after 180.004530655 seconds with 0.020508944 seconds cleanup. That failure and the separate D4 failures remain failures. This source/control result supplies no measured speedup, no whole native qualification and no complete economic total. Agent/NDU private tasks and provider calls remain outside this work.
