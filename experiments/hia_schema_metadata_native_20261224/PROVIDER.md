# Explicit native-backed schema methods (experimental, not the default)

The closed native metadata image in #1592 has an explicit read-only Python
adapter, `NativeSchemaMetadata` in `provider.py`. It is never selected by
`hia_schema.py`, the CLI, service, installer, verifier or agent dispatch.
It requires the exact pinned original native object/linked/source/evidence
and the explicit original source owner and loader helper digests; it validates
the ELF export/import/relocation inventory before loading, seals the exact
image and checks actual complete RX identity before and after each API call.
It refuses altered object or linked bytes and closed instances.
The previous actual #1547 cold PASS was scoped to that exact earlier tree;
later same-source repeat FAIL remains. The provider loads the already
validated image and does not claim a new admitted build.

The native functions own schema decoding, feature predicate, composite
mapping, profile length and words. Residual Python handles ordinary built-in
input/type behavior, bounded 24-byte ASCII encoding and full-width words,
interprets code zero as an error where original Python raises KeyError,
converts native 0/1 to bool, assembles and ASCII-decodes profile bytes,
renders the native primitive code as its fixed canonical spelling, and
manages the explicitly sealed image lifecycle. Unknown/composite feature
queries preserve the original empty-tuple False behavior without hashing
the feature; primitive queries preserve frozenset membership errors,
including the mutable-set membership exception. Exact built-in values,
including ordinary malformed values, are in the tested scope. Arbitrary
custom hash/equality or overridden string dispatch is deliberately
unsupported and refused before invoking callbacks; no universal Python
object-domain equivalence or implicit fallback is claimed.

Actual paired testing against original Python:
- 42 profile and 42 composite mapping comparisons, including 13 legal and
  29 malformed schema values; exact value types and exception arguments.
- 1,386 feature predicate comparisons across those schema values and 8
  legal + 25 malformed feature values.
- Total 1,470 exact API comparisons; altered object and linked artifact
  refusals, closed-provider refusal and custom callback refusal.
- Separate original process owner completed within 20+3 and clean ECHILD.

Reproduce using exact original source root on the import path and exact
object/image from native observation:
`test_provider.py --source-root <exact-parent> --object <pinned ELF object>
--linked <pinned linked ELF>` under unchanged owned process policy.
The original schema module and all ordinary callers remain unchanged.
No native installation, default provider selection, admission or production
claim. See `evidence/observed-explicit-provider.json`.
