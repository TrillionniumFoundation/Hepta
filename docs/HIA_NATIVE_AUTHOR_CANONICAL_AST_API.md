# New canonical author-AST receipt profile (actual standalone cross-runtime verification)

The previously qualified expression author path is pinned to exact original AST textual receipts, which Python3.14.4 correctly refused when comparing to 3.12.16. This candidate creates a **separate new receipt schema**, `hepta.hia.author-ast-canonical.v1`. It does not change or retag the existing receipt or normalize away any fields. The diagnostic's `show_empty=True` observation is not used as a replacement legacy receipt.

Original runtime AST node kind, exact frozen field roster, field names/order and optional values (None vs empty list) are explicitly represented. All four original source-position attributes are recorded when the node has them, primitive bool/int/string distinctly tagged, and nested field/list order and context marker nodes retained. Unknown nodes, absent fields, extra attributes, unbounded strings/integers/depth, cycles and source-position inconsistencies refuse; no implicit reconstruction of a missing field. Canonical JSON is ASCII escaped, fixed separators, ordered arrays, no dict-order dependence. The observed frozen author source had exactly the declared 33 kinds and identical class `_fields`/`_attributes` in the two actual runtimes; no arbitrary user-program AST admission is claimed.

The actual standalone proof wraps the actual package native totality and expression observation APIs, captures new canonical records *in addition to* complete original per-runtime raw receipts, compares canonical module bytes, expression event coordinate and canonical node hashes across both actual runtime profiles, and separately compares full authoritative native raw packets/output and existing memo/liveness/forwarding/fold receipts. Original full Core verification and final author 30381e13… required. The actual old 3.14 historical receipt mismatch survives; no source/default modification. No package integration is claimed; exact new-profile installed proof remains a separate requirement.

## Actual result
Executed against exact current joint pointer/expression source tree `0d338d050a654bb94f20b2f35f0880617105fa90`, support 5453 `e3c653bed2920b02074ed11ab8345516f476c9153cabc9689ec2b0cc3fa7d0f4`, both actual CPython 3.12.16 and original pinned 3.14.4. The six original explicitly selected helper images/manifests recovered exactly, no recompilation or original current cold admission. Both independent source-origin actual executions exited0. The new canonical module raw bytes are identical 3,703,519B/30,514 nodes SHA `f9d7a8839e586479ed6bf9bcad43966d00c787e9c12691c0bf7c4ed54f150bf6`. Complete canonical + native receipts raw bytes identical 22,302,338B SHA `75b33bfdf9b3df68565794eac4bed5b9677f3305e612dbf0a0c8136c5492182c`; 4218 native expression decisions, 9151 memo, 332 totality queries, 126 liveness/126 forwarding/1520 fold, 41 native raw transactional refusal controls, six canonical distinction controls, nine canonical refusal controls. Final original verified compiler bytes SHA30381e13… and raw Core d6cd67d… unchanged. Independent offline decoder validated all canonical node records and native frames/outputs, 35,980 event-node occurrences.

Original complete legacy receipts remain separately archived: 3.12 raw `ebb16741b6111f871271b7ac2ac28a319e7ba39a7724de3890754401d4a7be83`, 3.14 raw `d40bd7855f12f4eebb68cb7f777b681a823162895360f09c4ed49256f525be89`. Actual 3.14 totality receipt differed only in `module_ast_sha256`, 2630 expression AST dump strings differed; native packets/results and memo/liveness/forward/fold exact. Original complete 3.14 source and installed qualifier refusals preserved verbatim and not normalized. New versioned standalone custody evidence does not grant original 3.14 receipt admission.

Publication parent #2037 is safe source package evidence; actual source was exact joint local source tree rather than parent whole tree. No source or default/runtime registry changes. Every published compressed raw artifact is intact or exact named parts; reconstruct only by checking manifest part bytes and concatenating in order. `exact-artifact-inventory.json` binds both compressed and decompressed actual raw hashes.

The separate explicit source package candidate exposes `document_native_totality_memo_expression_canonical_ast_liveness_forwarding_fold`. It returns complete old legacy totality, expression and downstream receipts unchanged, and a distinct canonical module and expression receipt. The new module is a mechanical host custody serializer, not another native optimizer or user-program AST admission path. No native image/manifest or Agent/direct resource roster change. All six exact original native owners remain unchanged; no runtime-specific old receipt is normalized or retagged. Qualification must run the new explicit API from both source and the same isolated installed wheel under actual original 3.12.16 and pinned 3.14.4, keep original-profile refusal, compare complete new canonical raw receipt and original downstream native receipts; preserve original full author/Core verification and default results.

## Developer source-archive membership

The earlier standalone evidence above did not establish an installed-package
route. The later exact [Wave20 qualification](https://github.com/TrillionniumFoundation/Hepta/pull/2167)
separately observed this explicit canonical route from the bounded developer
sdist and its derived isolated installed package under CPython 3.12.16 and
3.14.4. Those historical observations are not inherited by changed source
and do not change the original runtime-specific legacy refusal.

See [the seven-owner developer source archive membership procedure](HIA_NATIVE_AUTHOR_SEVEN_OWNER_API.md#verify-the-bounded-developer-source-archive)
to check the declared archive members against a complete source checkout
before using developer tooling. The archive check does not execute the
canonical route, admit partial source as the complete original source closure,
or supply the required external historical helper manifests, images and
receipts. The ordinary wheel still excludes the external developer tools.
