# Current publication root: native construction and physical source binding

The publication-policy migrations and current prepare/sidecar products now have
a complete root candidate. This change materializes its three source endpoints:
the seven-component identity catalog, the HIA catalog program, and the root
construction graph. The physical-source replay is a separate required step.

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

## Remaining delivery boundary

Neither the candidate construction nor its physical root replay qualifies a
complete cold lifecycle, wheel, installed Worker/MCP, installation rebuild, or
whole HIA self-host. Further production graph and depot consumers must use the
actual current root identity. The current native contract must then be produced
through the existing native contract producer before final package qualification.
Old stacks and unique branches remain until their replacements and coverage are
established.
