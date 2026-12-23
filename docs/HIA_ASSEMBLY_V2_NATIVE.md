# Separate native HIA assembly v2 frontend

`examples/hia_bootstrap/assembly_v2_frontend.hepta` is an executable HIA
implementation of the four v2 conveniences. It runs as a separate image in the
explicitly built Linux x86-64 Agent stdio executable. This leaves the existing
compiler's per-image instruction, function and block budgets unchanged.

The path is `hia-native assemble` or `hia-native check-assembly`. The native
frontend writes v1 assembly and the existing HIA semantic/resource compiler
must accept it before the syscall adapter publishes either a compiled artifact
or the verification response. A successful expansion alone grants no semantic
authority. The frontend does not execute the submitted program, infer effects,
insert ownership cleanup, select an output profile, or optimize Core.

## Syntax and admitted domain

The source explicitly declares `hia-asm.v2` and primitive Core v8 or v9.
Comments begin at `#` only outside quoted JSON strings. Backslash and quote
state are tracked byte by byte; hashes and escaped quotes inside strings are
copied unchanged. Valid UTF-8 is accepted in comments and quoted content, while
invalid UTF-8, BOMs and unsupported control characters are rejected. Semantic
names remain bounded ASCII names. This frontend's whitespace is ASCII space
and tab, with LF or CRLF lines.

The entry-block abbreviation `block start(*)` copies the current function's
explicit `name:type` formals only when `start` is that function's named entry.
An abbreviation on any other block is rejected. Function boundaries reset
the saved formal list; there is no cross-function capture or inference.

`value:u8 = const 3` expands to `value:u8 = const() {"value":3}`. Decimal
integers, `true`, `false`, and `null` are the only literal spellings. Leading
zeroes, decimal points and a leading plus are rejected. The semantic compiler
still checks the declared type and range. `value:u8 = call helper(argument)`
expands to `value:u8 = call(argument) {"function":"helper"}`. Multiple explicit
results and `_` for no results retain the normal native call checks.

Canonical v1 source uses the existing byte-for-byte native wire path. It does
not acquire v2 comments or conveniences. The v2 frontend does not enlarge the
semantic compiler's primitive v8/v9 support: general Core, unsupported recursive
graphs, other targets, and arbitrary host functions remain outside this build.
The underlying native v1 parser remains the authority for ordinary operations,
attributes and control flow; this is not a claim of full hosted-parser
acceptance/rejection equivalence for every malformed spelling.

Input and expanded output are each bounded to 1 MiB. V2 additionally has at most
16,384 lines, 16,384 bytes per physical line, 128-byte identifiers and 256
items per explicit list. Oversize expansion refuses before any stdout is
published by the Agent executable. The separate image requires 128 bytes of
private scratch; the integrated path reuses the existing disjoint arena and
clears compiler scratch before semantic admission.

## Build, selection and evidence

`tools.generate_hia_assembly_v2_frontend` is a development-time authoring aid.
Its Python AST lowering produces checked-in explicit HIA source; no Python
expansion callback exists in the executable. `tools.build_hia_agent_stdio.build`
compiles that source with the selected native compiler and binds its source,
image and compilation receipt alongside the other images. The builder requires
a completed cold receipt matching the complete current source inventory.
The frame magic is `HIAAGNT2` and the build report schema is
`hepta.hia.agent-stdio-build.v2`.

`hepta.hia_assembly_native_profile.native_assembly_frontend_profile()` provides
detached metadata without selecting or installing a native binary. The normal
hosted MCP handler is unchanged. Merely importing this metadata cannot grant
native execution, cold qualification, or whole-product completion.

`tests.test_hia_assembly_v2_native` observes a hand-written expansion through the
independent Core VM, then executes the actual native frontend. Its cases compare
canonical Core bytes with the public parser, compare native machine bytes with
the canonical v1 route, execute all 256 inputs of a generated u8 function, check
function-local formals and literal/result variants, preserve quoted hashes and
escapes, reject malformed/control/UTF-8/budget cases, and retain downstream
semantic refusals. A four-image native executable runs with an empty `PATH` and
produces the same machine bytes for equivalent v1/v2 programs. The fixture is
explicitly development evidence; complete current-source cold and release
qualification remain separate gates.


## Equivalent quoted ASCII JSON words

The separate v2 image normalizes a complete JSON `\u00XX` escape only when
the decoded byte is an ASCII letter, digit or underscore. This is the existing
identifier alphabet, including attribute keys, explicit call names, cast modes
and `return_loans` origins. Normalization is inside quoted strings only and
preserves JSON values; a doubled backslash remains a literal backslash. The
original v1 path remains byte-for-byte passthrough.

The downstream semantic compiler still owns first-character, length, reserved
name, exact attribute, type, effect, ownership and loan checks. No arbitrary
Unicode name, punctuation, control character or malformed escape is admitted
by this normalization. Decoded duplicate keys remain duplicate tokens and must
be rejected. Explicit `const() {"value":-0}` accepts equivalent escaped key
spellings with the same exact-shape test; extra attributes, duplicates and
invalid `-00` are not rewritten into valid programs.

The original eight methods remain. Sixteen bounded author-byte fixture methods
bring the strict module gate to 24 methods. The original four-image method also
adds primitive v8/v9 positive and negative checks for these spellings, using the
same compiler, current-source cold admission, 20-second per-command timeout,
empty PATH, exact Core/machine-byte comparisons and rejection assertions.
Source fixtures are not native acceptance or current-cold qualification. Both
the generated source and the complete native gate require their own observations.
