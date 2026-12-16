# Current compiler readbuf/mutbuf loop profile: source qualification

Source commit 1c22ede4077bafaf7159138c43d12d8d7eff7c4e adds exactly twelve paths to 9315ae0627557c22330a0b757353dec43538e4a8. All retained source files are unchanged. The local execution used the full 123-file declared prior dependency closure plus the new profile files; it was not a full 11,384-file physical checkout. The complete Git metadata tree was independently recomputed separately.

The real compiler f112/f39 closure has nine blocks and 55 operations, with a mixed readbuf/mutbuf prefix and one b7-to-b3 back edge. It retains full source admission, actual interfaces and parameter names, complete edge staging, original active-call stack/depth budget and all allocated table limits. The old forward-only CFG profile remains unchanged. The new eight-block accepted source shape is an explicitly different profile. RDX is not loop fuel and symbolic origins are not runtime storage ownership.

Normal three-author generation and full Core admission passed in 9.548121226 seconds. The resulting HIA owners contain 48/80/21 functions and 3303/5454/1870 operations. All three raw canonical Core values are retained. The independent eight source/data controls passed with zero skips in 4.450808473 seconds (outer 4.744955772 seconds). The fixed source observer uses the original 180+3+3 second boundary and unchanged owner functions.

No new native compiler component, VM, target ELF or installed entry was run. The previous CFG native observations do not qualify this loop profile. The linked OS entry remains a trap; future native component compilation and actual two-object link consumption must have their own source-bound receipts.

SOURCE.diff is the complete twelve-addition patch. PROFILE_DELTA.diff compares the nine Python/document source files with the retained CFG counterparts for review. Every original author/control stream and full before/after physical source map is preserved. SOURCE_ORIGINAL_READBACK is a pure-data check of the actual observations and current source bytes; it does not assert Python executed-code attestation or machine-code correctness.

The prior CFG static peer is separately public at c9254333716fd9cf4f6b8bad35f3545bd604c34a, report 8e5d976df75c252d181550c3c2b467bb0b26ab2b. Its scope remains the old CFG profile.
