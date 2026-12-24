# Complete MCP diagnostic: finite Direct owned-caller observations

The actual standalone diagnostic takes one read buffer and two mutable buffers.
It requires 8,389,120 output bytes and 33,554,432 workspace bytes. The ordinary
Direct foreign-byte ABI remains limited to 1 MiB per range. Selecting its
standalone f0 with the required extent must refuse with E_HIA_BYTE_ABI. The
classic compiler's monolithic source capacity is also insufficient. Neither
boundary is relaxed here.

This independent development probe captures the exact original diagnostic and
catalog, regenerates the complete original source, and compares every original
function body with its independently verified test program. It appends only
test-owned scalar callers; their HIA code uses the existing buffer.new,
borrow, call, word-memory, loan.end and owner.drop operations to supply the
original required buffers internally. f0 is not a foreign export. The ordinary
Direct x86-64 emitter produces the shared image (existing linker/allocator
requirements remain). There is no G3 owner, standalone native diagnostic,
service, installed/default Worker, matching-source cold, production or whole
language refinement qualification.

The fixed 34 cases cover every catalog role's first-required error, valid
describe and slot status, required/type/enum/number/string/pattern/nested
priority, raw duplicate last-value semantics, sorted raw key precedence,
escaped error path, integer/fractional input, u64 overflow, and original
invalid role/mode/catalog framing. The expected compact JSON bytes follow the
reviewed original hepta-runtime
[check_with_catalog](https://github.com/TrillionniumFoundation/hepta-runtime/blob/fb39bb5e90c0b2254cd3ef316c6485ab05ceae89/src/mcp/hia_contract.rs)
order and original invalid-params rendering. This is a fixed independently
reviewed byte oracle, not execution of Rust or a generic JSON Schema proof.

Each returned length, each eight-byte output chunk and each final tail word
comes from a separate fresh original f0 invocation through an ordinary
HIA-owned caller. The host independently concatenates the returned chunks and
compares every expected byte. This is not one retained physical output buffer;
the internally owned buffers are dropped before the caller returns. The
original tail sentinel is observed separately; no full-buffer/guard-page
or universal memory safety claim is made.

Run on Linux x86-64 with a working linker and memfd seals:

```sh
python3.14 -I -B experiments/hia_word64_diagnostic_direct/run_direct_diagnostic.py \
  --source /absolute/current/examples/hia_bootstrap/mcp_input_diagnostic.hepta \
  --source-sha256 EXACT_SOURCE_SHA256 \
  --catalog /absolute/current/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json \
  --catalog-sha256 EXACT_CATALOG_SHA256 \
  --output /absolute/fresh/direct-owned-diagnostic-evidence
```

Every native group retains the original 128-call group bound and 20 wall/10
CPU/3 cleanup seconds, 256 MiB address space, 8 MiB stack. The native child is a
private driver step, not a standalone executable admission API. It reconciles
the fixed group and actual parent-produced image, uses sealed executable
bytes, and verifies loaded symbol mapping before and after observation. The
original process owner establishes completed cleanup and ECHILD. The parent
retains exact source, catalog, Core, Direct object/image, build receipt, fixed
cases, group requests, observations and process receipts. A mismatch leaves
HOLD; only all complete observations produce
DIRECT_OWNED_COMPLETE_DIAGNOSTIC_FINITE_PASS.

The separate actual G3 four-module compiler, classic ABI bridge and MCP
service owner still require their original full matching-source lineage and
guarded physical custody. The present test does not substitute for those
gates or relax their budgets.
