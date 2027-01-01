# Canonical scalar entry wrappers with HIA owned bytes

## Scope

This explicit development component moves one real backend algorithm into HIA:
the canonical scalar entry wrappers emitted by `_Emitter.wrapper`. The HIA
module reads owned immutable Core JSON bytes, selects admitted scalar exports,
constructs x86-64 wrapper bytes, and returns ordered wrapper effects in an owned
byte frame. It does not invoke the generic hosted object ABI to traverse Python
objects or call `Code` instruction methods.

The ordinary `_Function`, `_Emitter`, normalization, and prologue reference
implementations remain intact. A per-instance hook consumes the HIA batch at
the original wrapper invocation positions only while an explicit scope is
active. Function lowering, the generic Emitter runtime, ELF construction,
verification, finalization, and object publication still have their retained
owners.

**Globally retired generic object primitives: 0 of 18. Globally retired generic
adapters: 0 of 4.** This component replaces a concrete algorithm inside its
declared profile; it does not establish complete Core self-hosting or remove
the Python object runtime from the default pipeline.

## Explicit interface and admitted profile

The packaged HIA resource is
`examples/hia_bootstrap/owned_scalar_wrappers.hepta`. Its source generator is
`tools/generate_hia_owned_scalar_wrappers.py`. The ordinary package exposes:

- `hepta.hia_owned_scalar_wrappers.OwnedScalarWrapperSelection`: install an
  exact five-field manifest and bind its real source, image, and manifest files.
- `Selection.batch(wire, base_offset=0)`: obtain an immutable owned result from
  a single actual image invocation, with file and mapping checks before and
  after that invocation.
- `hepta.hia_owned_scalar_wrapper_selection.owned_scalar_wrapper_scope`: bind
  an installed selection to the retained real emitter for one explicit scope.

The unique manifest schema is
`hepta.hia.owned-scalar-wrappers-native.v1`. Its complete field set is
`schema`, `source_sha256`, `image_path`, `image_sha256`, and
`compiler_sha256`. The caller supplies the exact manifest SHA-256 separately.
Importing the module maps no executable image.

The real-emitter adapter accepts the exact ordinary `VerifiedProgram`,
`_Emitter`, and `Code` types with their canonical private state. It rejects
machine plans, foreign borrowed-buffer exports, SIMD selections, source maps,
noncanonical Code options, an already replaced wrapper hook, and a selected
generic Core-lowering owner. The component does not silently fall back after
a selected-path failure. With no explicit selection, the existing path is
unchanged; there is no environment-variable activation or new MCP permission.

The direct raw-byte unit is a bounded wrapper-shape interface. It is not a
Core verifier and does not authorize execution of supplied functions. Its
full-number JSON decoder is the retained Agent-data decoder; unrelated
fraction/exponent lexemes are not rejected merely because the wrapper scan
does not inspect them. The real-emitter path still obtains its canonical bytes
from the original verified program. Arbitrary custom Python mappings,
generators, subclasses, and their observable getter/allocation behavior are
outside this profile.

## Preserved byte effects and first refusals

The reference wrapper's foreign-buffer branch and non-scalar skip behavior
remain on the original generic path. The explicit canonical scope admits no
foreign exports. Within the declared scalar profile, the owned implementation
preserves the reference's order:

1. Determine whether the function is an allowed scalar export with at most one
   result.
2. Reject a reserved export name before emitting bytes.
3. Compute the aligned input/result stack frame and reject an excessive frame
   before emitting bytes.
4. Emit the original prologue and save every incoming argument through RAX.
   The first six arguments come from the retained ABI register sequence;
   later arguments load from `rbp + 16 + 8 * (index - 6)`.
5. Normalize each scalar argument, then prepare the two internal input/result
   pointers and emit the original internal call.
6. Load and normalize a non-unit scalar result, then emit leave and return.
   Empty and unit result signatures perform no result load.
7. Append the original ordered symbol and export metadata.

The internal call is not merely an instruction-byte comparison. Its fixup is
bound to the global Code offset and the original internal function symbol.
The adapter preserves the order `emit(e8)`, append the relocation, then append
the placeholder and remaining bytes. Each fixture compares the full byte
prefix, symbols, relocation offsets/types/addends, exports, wrapper call
boundaries, and exception type/arguments.

The HIA code-budget path records the same prefix retained by an individual
atomic `Code.emit` refusal. The adapter applies only that prefix and raises at
the original wrapper row. It does not publish later rows merely because the
batch was computed earlier. The original final checks for missing exports,
the 1–128 entrypoint range, text size, and `Code.finalize` still run in their
original order. Complete-caller controls compare the final object bytes and
the original re-emission/publication path as well as the wrapper-only tuple.

The canonical adapter uses bulk bytearray extensions to publish owned bytes.
It does not claim identical `MemoryError` timing or arbitrary Python subclass
side effects. Such behavior is not used as an equivalence premise.

## Owned representation and custody

The result uses a 256-byte header (32 little-endian 64-bit words), 128-byte
ordered rows, an owned code-byte area, and an owned name area. The public
consumer validates the exact frame sizes, header version and status, reserved
words, input extent, same-invocation tag, row order, offsets, byte ranges,
symbols, and refusal projections before exposing a `WrapperBatch`.

The explicit bounds retain 8 MiB of input, 262,144 decoded nodes, depth 64,
1,024 functions, a 64 KiB wrapper frame, and the canonical 64 MiB Code limit.
These bounds do not override the retained emitter's later 16 MiB text or
1–128 admitted-entrypoint constraints. Workspace-size failures and malformed
frames are independent refusals and are not projected as an original
successful wrapper.

A binding records the actual input, source, image, and scratch extents.
SHA-256 fields and the nonce have distinct roles: the caller checks captured
bytes and physical ownership; the nonce labels one call. The returned frame
does not authenticate arbitrary externally substituted hashes and is not a
transferable proof or admission receipt.

The Selection captures real source, image, and manifest snapshots. It rejects
same-path replacement, changed bytes or metadata, symlinks, and drift while a
call is executing. The loaded observation separately verifies the exact
ctypes function-pointer type, argument and result ABI, entry address equal to
the admitted mapping, one readable/executable/nonwritable range, and all loaded
image bytes. Both the direct image call and the Selection check the bound
owners before, after, and through exception-finally paths. These observations
do not defend against arbitrary malicious mutation elsewhere in the same
process.

The qualifier counts the thin `_invoke_native_entry` boundary while leaving
the actual `_entry` as its original ctypes pointer. It records attempted and
returned entries separately. Entering a counter, creating an output directory,
or receiving an inner JSON status is not evidence that the image returned.

## Generator and source observations

The generated module contains 54 functions, 744 blocks, and 3,998 operations
including terminators. Its maximum function and block parameter counts are 10
and 15. The HIA bytes are 195,843 bytes with SHA-256
`122cf25ac7b5ef307904ce4d99772100eeec7aba050be95ebbe0170cd6d0f24b`.

The nine reused machine-encoding helper functions and fifteen full-number
Agent-data decoder functions have explicit AST identity controls. The old
four reference definitions also retain their complete AST identities. This
does not equate the whole HIA unit with the old wrapper for untested inputs;
it makes source changes and reused algorithm boundaries reviewable.

The frozen 122-row reference gzip is 174,855 bytes with SHA-256
`200a374a6148da025755d5b1fedd0598af775b111b95f5436eda49ae68699cfc`.
The source-VM runner executed 109 of these rows, four real short-buffer
invocations, twelve real-emitter emission/re-emission observations, and one
public owned-lifetime invocation: **125 private VM entries plus one public
VM entry; native entries 0**. Original VM limits remained 3,000,000 steps,
256 MiB heap, and depth 256. Its complete result is 172,584 bytes with SHA-256
`9c1b7ab706ad6bfe00756a76e1689404a81b2f0b8651f4c6b73b4f4a1b211233`.

The independent protocol sample v2 is a new lossless projection of that
actual run's first call, `identity-bool`, with base offset 19. It binds the
original result, input, state, and per-call record hashes. Its gzip is 1,589
bytes with SHA-256
`d1e9e57970cc5606c796b742a95375fda60889c27e19b2e58cf490c05d97586e`.
It is not a reconstruction of the older six-VM smoke packet or its lost
derived v1 sample. The older smoke archive remains separate Library evidence.

Source controls completed 17 methods with no skips, expected failures, or
errors. They cover the original ten source/real-file/frame controls plus
seven native-recipe controls: the full fixed plan, reduction/limit rejection,
modified fixture bytes, output/file boundaries, actual VM tuple projection,
unplanned-FFI refusal before pointer reads, and a real symlink-preserving
archive round trip. These tests do not map or execute the native image.
The preliminary runner failed before test discovery because a namespace
package path did not support `insert`; a new external runner used an explicit
path list. That failure and the successful source-only run have separate
owners and original records.

## Permanent native qualification plan

Run the permanent tool only from a complete clean exact Git checkout:

```text
python3 -I -B tools/qualify_hia_owned_scalar_wrappers.py \
  --expected-commit FULL_LOWERCASE_40_CHARACTER_COMMIT \
  --output /absolute/fresh/private/output
```

The output must be new, canonical, and outside the source checkout. The tool
rejects promisor/partial-clone objects, alternates, source filters/includes,
replacement objects and grafts, inherited source overrides, and inherited HIA
selector configuration. It checks strict Git fsck, exact HEAD/tree, all tracked
raw blob bytes and executable modes, and all tracked files' physical identity.
These checks do not claim that every internal `.git` inode is independently
retained.

The source-only fixture preparation freezes the original 122 records and all
seven original complete-emitter callers before building or loading the wrapper
image. The existing B0, B1, B2, and component-build controls remain; B1 must equal
B2. **This component build is not a full B3 cold self-host qualification.**

The complete fixed native denominator is:

| Group | Original cases | Actual component entries | High-level observations |
|---|---:|---:|---:|
| Ordinary wrappers | 44 | 88 | 88 |
| Refusal ordering | 16 | 32 | 32 |
| Code-budget partial writes | 42 | 84 | 84 |
| Internal indices | 2 | 4 | 4 |
| Large internal indices | 5 | 10 | 10 |
| Large argument/frame boundaries | 6 | 12 | 12 |
| Large export inventories | 2 | 4 | 4 |
| JSON number lexemes | 5 | 10 | 10 |
| Complete retained emitter callers | 7 | 13 | 7 |
| Protocol and real custody | 120 controls | 30 | 120 |
| **Total** | **122 raw cases + 7 callers + protocol** | **287** | **371** |

Every raw case runs both a direct-image path and a real installed Selection
path. Six complete callers run both emission and the original publication
re-emission; the seventh retains the original final 129-entrypoint refusal,
so it contributes one entry and no successful publication. Build-stage image
entries are recorded separately and are not included in 287.

The thirteen large cases are mandatory:
`internal-index-{99,100,999,1000,1023}`,
`frame-params-{511,512,513,8190,8191,8192}`, and
`all-exports-{128,129}`. Their omission cannot be covered by the smaller
source-VM result.

The protocol/custody group contains one actual positive invocation, six actual
raw-ABI refusals, twelve real source/image/manifest file mutations, three
file-drift-plus-exception cases, seven loaded-owner mutations, and one
preserved original exception: 30 actual entries. The 120 observations also
include all header/row/byte corruptions, scratch and return-type boundaries,
caller binding checks, pre-entry and pre-mapping refusals, and profile guards.

The raw ABI preserves two different refusal boundaries. State size at least
256 and arena size at least 128 permit the entry to initialize its result
trailer before a later workspace-size refusal. The one-byte-short state and
arena cases therefore allow changes only in that trailer. State size 255,
arena size 127, invalid base, and invalid budget refuse before initialization;
their allocations remain unchanged. The qualifier retains the complete
guarded allocations and distinguishes these cases rather than imposing an
incorrect blanket no-write rule.

Every native group keeps the original 20-second wall, 10-second CPU, and
3-second cleanup bounds, with 256 MiB address space, 8 MiB stack, 16 MiB per-file
limit, 32 file descriptors, and 1 MiB stdout/stderr capture. Submitted raw
wrapper bytes run with the host JSON parser, old wrapper, normalization,
prologue, and Code instruction callbacks forbidden. Whole callers allow the
retained function lowering and forbid fallback specifically across the
selected wrapper boundary. The parent independently reconciles complete
input/state/arena captures, ordered effects, actual FFI entry/return records,
loaded bytes, caller bindings, original object bytes, and refusal results.

The child and inner `result.json` do not determine final success by themselves.
Qualification requires every original owner to succeed within its bounds,
complete cleanup evidence, all planned groups and observations, unchanged
full source and build artifacts, a verified archive, the final source
observation, `completion.json`, and the outer process's confirmed exit zero.
A missing or partial child result leaves its completed-entry count unknown;
reported completed groups provide only a lower bound.

Archives retain original payload bytes and exact symlink text without
following symlink targets. They are backups, not substitutes for the original
inode/mapping custody. The original execution locations and owner receipts
remain the evidence for those observations.

## Current acceptance boundary

At this document's initial delivery, the 125+1 source-VM observations and
17 source-only controls have passed. The permanent 10-group / 287-entry
exact-commit native plan has **not yet executed**. A later native result must
name its own complete source commit, build inputs, actual image, owners, and
archive; it cannot inherit the VM result as a native PASS.

Even a complete local native result would establish this finite explicit
Linux x86-64 scalar-wrapper profile. It would not prove all Core algorithms,
remove the remaining hosted primitives/adapters, establish Mac or Android
wrapper compatibility, authorize arbitrary target-object execution, or
demonstrate a performance advantage over C++ or Rust.
