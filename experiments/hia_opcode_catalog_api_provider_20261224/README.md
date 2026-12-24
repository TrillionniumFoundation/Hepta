# Explicit native-backed detached opcode catalog API (no default routing)

This read-only experimental provider uses the original native static catalog
observations in #1580 (v8/v9) and #1584 (v1–v7), plus the exact native
schema selector / explicit provider in #1592/#1595, to implement the
original detached `opcode_catalog(schema)` API in a separately selected
host object. No existing Python module, caller, CLI, service, installed
route or admission authority is changed. It is not an implementation of
the entire CLI or a production release.

A new explicit instance requires the exact original #1547 source owner,
the two prior catalog experiment source roots and artifact directories,
and the native schema experiment source/artifact root. Before accepting
queries, it binds all 28 prior source/pin/evidence/object/linked identities
and exact contiguous chunk extents. Primitive name routing uses the actual
native schema selector and kind; the original default spelling is v9.
Every used chunk is opened fresh, sealed, checks exact object/linked
ELF text, symbol/dependency/relocation inventory and actual live RX bytes
before and after readback, rechecks source/object/link bytes, compares
all u64 words/padding and invalid high indices and assembles the complete
exact catalog bytes. No native compiler reexecution or host emitter is
used here.

The original Python API has tuple fields in dataclass projections and
observable dict insertion order that are not carried by sorted JSON.
`author_shape.py` derives exact container path/type/key-order metadata
from the original opcode_catalog and exact source module, bound by
`shape.json` SHA
`80686b9c1eca928452a2ecf940278c3d76b100ca0f057e1cefa1a884d08822e0`.
The residual Python adapter assembles native bytes, decodes JSON, restores
original exact tuple/list/dict structure and dict insertion order (not
values), verifies restored pretty serialization equals native bytes, and
preserves original OpcodeRejected/TypeError behavior in the explicit
ordinary-built-in scope. Arbitrary custom Python hash/equality hooks
remain outside this provider, refused before dispatch rather than called.
No value is sourced from the original Python catalog during provider
execution; it is used as the independent comparison only.

Actual independent 20+3 owner completed cleanly: 12 valid API comparisons
(all nine schemas, explicit None/default/no-argument and detached mutation
isolation), 29 original invalid domain exception comparisons with exact
exception type/arguments and no chunk reads, 40 actual sealed native
chunk loads and 34,090 native word/length/invalid calls. Exact recursive
Python types, values and dict order, exact pretty serialization for all
nine; fresh detached mutation isolation. Two altered artifact refusals,
incomplete host shape refusal, closed provider/custom dispatch refusal.
This is not a performance comparison or general Python object-domain
equivalence. The original prior #1547 admitted cold PASS is historical
input custody; its later same-source repeat remains FAIL. The three
earlier static experiments remain independent evidence, not one combined
cold qualification.

Reproduce `author_shape.py --source-root <exact1547-parent> --check`.
Use `test_provider.py` with explicit `--source-root`, `--schema-source`,
`--schema-artifacts`, `--legacy-source`, `--legacy-artifacts`,
`--current-source`, `--current-artifacts` under original per-process
owned execution. The exact source roots can reside in a joined checkout
provided their pinned files are unchanged; the original source-owner
loader imports remain explicitly selected. See actual identities and
results in `evidence/observed-catalog-api-provider.json`.
