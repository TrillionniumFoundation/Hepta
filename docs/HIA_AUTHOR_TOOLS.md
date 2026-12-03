# Installed HIA author tools

The explicit reference companion wheel installs two author APIs. The default
native wheel and the eleven-tool MCP catalog keep their existing boundaries.

## Source locations for an exact source snapshot

`hepta.hia_source_locations.locate_assembly(source_bytes, expected_sha256=...)`
first checks the supplied SHA-256, then uses the existing assembly diagnostic.
It preserves the acceptance decision and original diagnostic. Its advisory
primary and related spans use zero-based, half-open byte offsets and one-based
UTF-8 byte columns. CRLF occupies two bytes. Ambiguous errors return
`unknown`; changed source bytes return `stale` without running the checker.
`format_compact` preserves the full source hash and all reported spans.

The installed command is:

```sh
python -m hepta.hia_source_locations input.hepta --expected-sha256 SHA256 --format compact
```

The default output is JSON. Stale source exits with status 2. The compatibility
command at `tools/hia_source_locations.py` delegates to the installed API.

## C declarations for a reference-emitter build

`hepta.hia_c_header.describe_abi` and `generate_header` explicitly invoke the
reference emitter. They retain the author interface introduced at
`9d07f98fda026d8d5c83e4e3a56be2a8ca556db2` (#1005). Their object hash describes
that emission; it does not identify a separate native/MCP build.

```sh
python -m hepta.hia_c_header --source input.hepta --borrowed read_at=8 --format header
```

Scalar functions return their declared C scalar directly. Only explicitly
selected borrowed-byte functions expand each loan into pointer and uint64 length
parameters and return a uint64 word with ABI status in bits 32–63 and the Core
u32 result in bits 0–31. Read-only pointers are const-qualified. A caller must
supply the same explicit function names and positive extent limits used by the
builder. The header rejects hosted C reserved names and macro collisions.

## C declarations for an existing native object

`describe_object_abi(program, object_bytes, build_receipt,
export_inventory=..., foreign_buffer_exports=...)` and
`generate_object_header` never import or call a machine producer. They:

- reverify the supplied immutable Core;
- inspect the exact ELF64 x86-64 relocatable object's defined and undefined symbols;
- require agreement with the separately supplied inventory and the original
  object-build receipt;
- bind Core hash, input hash, object hash, object size, target, ABI profile,
  complete export set and every explicitly requested borrowed extent;
- reject unknown receipt schemas, shared-artifact receipts, missing ABI fields,
  undeclared imports, stale identities and inferred borrowed boundaries.

The accepted receipts are the existing
`hepta.hia.program.direct-native.v1` object receipt (scalar or explicit
borrowed-byte profile) and `hepta.hia.program.selfhost-native.v1` scalar object
receipt. Use the original object receipt, not a linked shared-image receipt or
an untyped MCP response envelope. An inventory is a JSON object with exact
`defined` and `undefined` name lists. The API recomputes those lists from the
object even when the caller has already checked them.

```sh
python -m hepta.hia_c_header --source input.hepta \
  --object actual.o --build-receipt object-build.json \
  --export-inventory object-inventory.json \
  --expected-object-sha256 OBJECT_SHA256 \
  --expected-build-receipt-sha256 RECEIPT_FILE_SHA256 \
  --borrowed read_at=8 --output declarations.h
```

Supplying any object-mode option requires all five object/receipt/inventory/pin
options. Outputs use the existing no-replace publication operation.

These are declaration and identity checks. Symbol inventories and producer
receipts do not prove instruction semantics, allocation provenance, pointer
liveness, final loaded bytes, or permission to execute. The descriptor marks
refinement and execution authority false. Existing independent final-ELF and
loaded-mapping validation remains necessary for those separate claims.

## Qualification

The original three #1005 test modules retain their thirteen methods and frozen
36-case source-location fixture. New supplied-object controls reject altered
receipts, inventories, machine targets and extent selections. A fresh isolated
Python process blocks producer imports while generating declarations. GCC and
Clang compile independent C11 function-pointer assertions and execute scalar,
read-only, mutable and mixed register/stack callers against the actual object
passed to the author API.

Unit-test objects are explicitly reference-emitter fixtures. Qualification of
a common release additionally requires these installed APIs from its reference
companion and actual native/MCP objects from the same accepted native package.
A source test or an earlier release's successful calls do not satisfy that
installation gate.
