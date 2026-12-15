# Named Selected Core: raw Core connection boundary

Status: implementation interface plan, not parser or native qualification.

## Current mathematical module

The new module `formal/selected/HiaNamedSelectedCore.lean` defines a named AST, a source interpreter that looks up names, and an independent compiler that allocates positional registers. The target semantics is exactly the existing `HiaSelectedCore.Program`; the original SelectedCore and RegisterSafety models are unchanged.

The intended principal theorem is:
```lean
compileNamed source = some target →
executeNamed source x y = execute target [x, y]
```
The companion theorem gives a concrete successful result on both sides for every pair of 32-bit inputs. Acceptance includes distinct parameter names, 1–128 operations, defined operands, fresh outputs, and a defined return name. The algorithm accepts typed constants, wrapping addition and wrapping subtraction. A four-step const/add/sub/add example and source-name rejection examples exclude an all-rejecting implementation. These mathematical claims passed the pinned Lean 4.19.0 kernel in attempt-003; attempt-001 remains UNKNOWN and attempt-002 remains a preserved elaboration failure. They are not parser or product qualifications.

## Minimal independent raw-input entry

Add a separate Lean entry that consumes the original Core JSON file directly. It must not consume the Python exporter's positional register stream as its source AST. Its stages are:

1. Read the complete raw bytes once and retain their length and SHA-256 in the observation record. Preserve the original file as an artifact. The JSON parser and file I/O remain trusted, unproved boundaries.
2. Parse one explicit standalone `hepta.hia.program.v6` document. Check one function, exactly two `u32` parameters, a single `u32` result, empty effects, one entry block, identical function/block parameter lists, and a single-value `ret`. Reject structured source, nested control flow, unsupported types or operations, malformed arity, and unexpected selected-profile fields. Duplicate JSON keys require an explicit reject-capable boundary; do not silently assume a map parser preserves them.
3. Build `NamedProgram` using the source's actual parameter names, output names, operand names, constants and return name. A constant must be a JSON integer in [0, 2^32); reject a boolean, negative number, fraction or overflow instead of silently reducing it. `const` has zero arguments and exactly the value attribute; add/sub have two arguments and empty attributes. Each instruction has one `u32` output.
4. Call the proved `compileNamed` algorithm, retaining its explicit rejection result. Do not replace the generated target with a known x+y program, and do not rename an existing Python-exported target as the Lean compiler's result.
5. Produce a small certificate module containing the actual named AST literal, the returned positional Program literal, and an acceptance theorem checked by the Lean kernel. The generic refinement theorem then supplies all-input semantic equivalence. Record the complete certificate bytes and its dependencies.
6. Independently run the pinned kernel over the exact original base models, new compiler module, and certificate, and print the acceptance/refinement axiom inventories. Preserve raw stdout/stderr and actual exit. A runtime success from `lean --run` alone is not a kernel proof of the certificate.

An initial entry can render the typed AST after the Lean JSON parser, then prove conversion on that AST in the certificate. This moves name allocation into the proved algorithm. It does **not** prove that raw JSON parsing or AST rendering faithfully implements all production Core semantics. A later pure decoder refinement theorem can address the structured Json-to-AST step; byte-level JSON parsing and I/O are a separate obligation.

## Exact existing example to consume

The original file `formal/selected_u32_bias.core.hepta` is 1,017 bytes, SHA-256 `e06a4ecd471ce2381140b51e89a08d39eed9809cea9e84788b4a7dff57d0d377`, Git blob `1e1e912cb6d4389771cf1881d96380a95edbd580`. It contains parameters left/right and these source operations:

- sum := left + right
- bias := 17
- biased := sum + bias
- restored := biased - bias
- return restored

The expected allocation is left=0, right=1, sum=2, bias=3, biased=4, restored=5. The target is add 0 1; literal 17; add 2 3; sub 4 3; result register 5. This mapping follows the source and compiler; it is not a replacement for the compiler's actual acceptance result.

Use that original file for the first independent raw-input connection. Source controls should retain the original bytes and change only the declared defective field: undefined operand, duplicate output, and undefined return. Such data tests validate the entry's rejection behavior but do not prove the parser.

## Claim boundaries after connection

A successful kernel check would prove that the particular decoded named AST, and generically every accepted named AST in this profile, has the same semantics as its generated positional Program. It would not prove the existing Python exporter, production verifier, LLVM/native emitter, ELF decoder, solver, ABI, loaded bytes, operating system or hardware. No HIA/native fixture, owner injection, product build or product workflow is part of this work.

The existing `tools/qualify_hia_selected_formal.py` and its tests stay unchanged. A new independent entry must expose a distinct result schema/profile; existing historical formal results are not re-labelled as qualification for the new path.
