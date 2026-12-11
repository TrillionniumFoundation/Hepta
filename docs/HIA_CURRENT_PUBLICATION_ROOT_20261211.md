# Current publication root: native construction and physical source binding

The publication-policy migrations and current prepare/sidecar products now have
a complete root candidate. This change materializes its three source endpoints:
the seven-component identity catalog, the HIA catalog program, and the root
construction graph. The first physical-source replay has now passed for its
explicit source snapshot. The later metadata successor is a fourth source
relationship and requires a fresh replay from the final combined source.

## Observed construction

The clean source was commit `60e0b303f80b8fa05f9b096e4330dcde39591424`, tree
`e4418cb58cbe17e205541e6fedbcfb56e489cd4c`. The actual native constructor made
308 successful bounded calls. Both strict root runs retained all 1,867 nodes,
578 comparisons, and one publication. Their complete observations and output
buffers were identical. The observed root product was 12,948,240 bytes, SHA-256
`2b01d82b0f137c7141cad9cea0f40c9f7f5850b9b9d0caeb84ee31e44fb87d96`.

The graph changes exactly 26 typed identity literals for actual changed products
and sources. It preserves every execution operation and comparison, and the
complete inverse reproduces the original graph. The existing 19 identity
subjects remain; seven explicit publication/sidecar subjects complete the scope.
The catalog changes only the size and digest of its existing prepare and
sidecar records. All other records, exports, and record order remain unchanged.

The complete candidate receipt is retained at
`docs/hia_current_publication_root_evidence/candidate-construction.json.gz`.
It records 465 physical inputs: 460 repository sources and five external
component/compiler inputs. The actual external prepare and sidecar products
are bound to the separate 104-call physical construction and all 162 of its
actual source inputs. No original source file is substituted during execution.

## Physical-source validation

`tools/hia_current_publication_root_successor.py` validates the complete receipt,
all three old and new source endpoints, the full source inverses, the original
460 input identities, and all 162 external-component source identities. Its
source-only result is not an execution receipt.

`tools/verify_hia_current_publication_root.py` requires a clean explicitly named
Git source and executes the actual root graph twice with an empty source-override
map. It checks all 578 comparisons, the complete product buffers, equality with
the candidate's full observations, and unchanged captured inputs. It records its
own actual source, inputs, native calls, and result. Candidate evidence alone
does not satisfy this physical replay.

The graph interpreter and original construction assertions are unchanged.
External dependencies are built through the retained product registry; this
component observation does not claim that every dependency graph has executed
all of its statements. A complete release run remains necessary.

## Actual physical replay and current metadata

The physical replay completed at commit
`9453e0aedb82c470faec2edf93a92997f71ce368`, tree
`1d34020d2007920ce9b2dc689131a82f9d132e34`. It made 264 successful native calls,
captured 469 complete inputs (464 repository sources and five external inputs),
and executed the root twice with an empty source-override map. Both complete
observations matched the candidate, all 578 comparisons passed, and both
complete products had the size and digest reported above. The process exited
successfully after 67.69 seconds. The compressed record is retained as
`docs/hia_current_publication_root_evidence/physical-current-root.json.gz`.

The subsequent default-admission and package integrations change some captured
host Python inputs. This 9453 record remains evidence for its original source;
it is not qualification for those changed inputs.

The previous root metadata still described a 12,899,088-byte product. The new
`tools/hia_current_publication_root_release.py` preserves that entire metadata
as its historical predecessor and records the actual constructed root product,
its exact construction source, complete evidence, and current component
identities. The current metadata is 144,104 bytes, SHA-256
`8e6822023bb540345609672677f8ac0449fc111f19ee3516d57ab24df21834d7`.

Only the original graph's two metadata-identity literals change in this next
step. Combined with the preceding 26 literals, the four-source relationship
contains 28 identity-literal edits and preserves every original execution and
comparison operation. Its complete inverse reproduces all four predecessor
files. The resulting 107,716-byte graph has SHA-256
`c5f20e4523dc59762f5014299ace8281fe0c6cf1ccf1c02fb892bface21f0e8a`.
Current execution and whole-delivery qualification remain false in this
metadata until separately observed through the production pipeline.

## Remaining delivery boundary

Neither the candidate construction nor its physical root replay qualifies a
complete cold lifecycle, wheel, installed Worker/MCP, installation rebuild, or
whole HIA self-host. Further production graph and depot consumers must use the
actual current root identity. The current native contract must then be produced
through the existing native contract producer before final package qualification.
Old stacks and unique branches remain until their replacements and coverage are
established.
