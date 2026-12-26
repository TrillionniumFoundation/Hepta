# Explicit native ELF field writer v1

## Scope and current status

This candidate implements the byte emission performed by the four fixed
`struct.pack` formats used in `tools/hia_machine_object_policy.py`. The HIA
program checks a closed, 160-byte input frame and writes a 24-byte or 64-byte
record using the existing HIA buffer operations. It uses the original HIA
compiler and the existing immutable native-image loader.

The hand-written authoring and integration code are a draft. The generated HIA
file, matching support contract, fresh cold build, independent VM controls and
native controls must be produced and reviewed before this family is qualified.
No default selector, Agent tool, Worker registration or original test is changed.

The object policy still uses its original HIA continuation family. The general
18-operation object bridge remains hosted. This change replaces one finite
destination of `CALL`; it does not retire `CALL`, sorting, dictionaries, Python
object identity, arbitrary integers, callbacks or exception propagation.

## Existing eighteen operations

All eighteen are dispatched by
`hepta.hia_core_lowering_native.LoweringSession._primitive`. The operation is
selected by HIA and the host supplies the requested object observation. Numbers
below are the original `tools.hia_core_lowering_ir.OPS` values. Handle arguments
refer to the current single-use session; raw integers such as operation selectors
and counts are not object handles.

| ID | Operation | Arguments | Results and hosted action |
|---|---|---|---|
| 1 | GLOBAL | name handle | One handle: `owner.global_value(name)` |
| 2 | ATTR | object, name handles | One handle: `getattr` |
| 3 | SET_ATTR | object, name, value handles | No handles: `setattr` |
| 4 | ITEM | object, key handles | One handle: indexing |
| 5 | SET_ITEM | object, key, value handles | No handles: assignment by key |
| 6 | CALL | callee handle; raw arity; four positional handles; keyword-name/value handles | One handle: actual callable invocation, at most four bound positional arguments |
| 7 | PACK | raw collection kind and count; handle vector | One handle: list, tuple, set or dictionary allocation |
| 8 | ITER | object handle | One handle: actual `iter` |
| 9 | NEXT | iterator handle | Flag 1 and one item handle, or flag 0 and `None` on `StopIteration` |
| 10 | TRUTH | object handle | Truth flag and no handles: actual `bool` |
| 11 | BINARY | raw operator selector; left/right handles | One handle: Python binary or in-place operator |
| 12 | UNARY | raw operator selector; operand handle | One handle: Python unary operator |
| 13 | COMPARE | raw comparison selector; left/right handles | One handle: comparison or membership observation |
| 14 | UNPACK | iterable handle; raw arity 1–3 | The original number of unpacked handles, with original iteration/error behavior |
| 15 | SLICE | low/high/step handles | One handle: Python slice allocation |
| 16 | APPEND | list/value handles | No handles: `list.append` |
| 17 | IMPORT | No arguments | One handle: the fixed `VALUE_REGISTERS` tuple; not unrestricted module import |
| 18 | RAISE | exception handle | Raises that actual exception; no response packet |

`LoweringSession.observe` consumes the pending permission before any foreign
observation, registers the result identities and produces the original 128-byte
response. `NativeMachineObject` inherits this bridge and adds its documented
literal, callback, generator, long-call and eight-item-unpack transports.
`tools/hia_machine_object_ir.py` authors the ELF policy into those operations;
it does not supply a native implementation of the Python object runtime.

## Selected cut

The original ELF policy calls these four formats:

| Native mode | Original format | Output | Used for |
|---|---|---|---|
| 1 | `<IBBHQQ` | 24 bytes | ELF symbol entries |
| 2 | `<QQq` | 24 bytes | ELF RELA entries |
| 3 | `<IIQQQQIIQQ` | 64 bytes | ELF section headers |
| 4 | `<16sHHIQQQIHHHHHH` | 64 bytes | ELF file header |

The wire contains little-endian u64 words for transport. It does not contain
the packed output record. The signed RELA addend is transported as its u64
two's-complement bit pattern. Exact Python integer and prefix-byte admission is
separate from native frame validation; arbitrary `__index__`, bytes truncation,
foreign struct objects and other format strings are outside this explicit
family.

| Offset | Length | Field |
|---|---|---|
| 0 | 8 | ASCII `HIAFLD01` |
| 8 | 8 | Mode 1–4 |
| 16 | 8 | Numeric field count: 6, 3, 10 or 13 |
| 24 | 8 | Byte-prefix length: 16 for mode 4, otherwise 0 |
| 32 | 16 | Exact prefix bytes for mode 4; otherwise all zero |
| 48 | 104 | Thirteen u64 field slots; unused slots must be zero |
| 152 | 8 | Reserved zero |

The HIA program rejects every unknown mode, count mismatch, nonzero unused
slot, nonzero reserved word, invalid prefix framing or out-of-range short
integer before the first output store. Output capacity must be at least the
selected record size; workspace capacity must be at least eight bytes. The
workspace is not written. The input, unused output tail and surrounding
canaries remain unchanged. Frame refusal is `0xffffffff`; capacity refusal is
`0xfffffffd`; success is the exact record length.

## Source-bound integration

`tools/build_hia_object_fields.py` requires the existing completed matching
cold report, including the original 180-second qualification and 3-second
cleanup limits. Every new family source must belong to that cold source
closure. Missing contract membership rejects before creating output. The
builder invokes the original `compile_stage`, retains the original receipt
and rechecks source, compiler, cold report and produced image.

`native_object_fields_scope(object_manifest, fields_manifest,
fields_manifest_sha256, namespace)` is explicit. It first admits the original
machine-object bundle. A new private owner uses the original images, pool,
ABI, modes and namespace; only its canonical `struct.pack` destination uses
the source-bound field image. Other object observations retain their old
transport. A replaced or foreign struct namespace rejects this scope instead
of silently selecting a different implementation.

The existing implementation identity includes the new manifest, native image,
HIA source and adapter source. Scope retirement rechecks those bindings. The
new family calls the original scheduling-scope guard; it does not add itself
to an existing Worker bundle or broaden its permissions.

The ordinary `write_elf_object` and `emit_program_machine` entries can execute
inside this explicit scope. The original v1 selector and behavior outside the
scope are unchanged. The three original retained ELF policy functions remain
available to the original tests and are forbidden during the new selected
native integration test.

## Required acceptance

Acceptance must retain the old machine-object source/native suite, its original
55 reconstructed cases and callback/exception controls. New independent VM
and native tests compare all four record layouts against the original Python
struct encoder, including high u64 bits and signed addend boundaries. Raw-frame
negative controls check refusal before effects and intact buffer tails.

The integration control executes the actual original HIA ELF policy through
the ordinary entry, forbids retained ELF functions and any direct host
`struct.pack` target, records actual field-image entry calls, and compares the
complete ELF bytes. The result must also bind the new implementation identity.
Bad manifest pins, warm source drift and unregistered Worker selection must
refuse without falling back.

Before running those tests, add the new sources to the original selfhost
source contract and append the new test classes to the existing CI gates.
Generate the committed HIA and support JSON using the original generators in
a separate checkout. Those integration changes are intentionally separate
from the currently active native LEA candidate and must not rewrite its
source, contract or evidence.

## Installed-package acceptance control

The additional installed control builds an actual source distribution and wheel,
installs that wheel into a private directory, and runs the installed field adapter
in a separate `-I -S -B` process with an empty `PATH`. The complete installed Python
inventory and field source are compared with their source digests. The consumer
rejects authoring/test imports and subprocess creation, observes the actual admitted
field image used by the object owner, checks all four field formats and complete
ELF bytes, and forbids retained ELF functions and host `struct.pack` CALL targets.
An incorrect manifest pin and changed or absent installed HIA source must refuse;
the installed resource is restored after each observation.

This is an acceptance requirement, not a declaration that the new control has
passed. The original source/VM checks and seven native controls remain unchanged.
The new control is the eighth native method and does not retire the hosted
18-operation bridge or add default/Worker selection.

## Complete original callers with native ELF fields

This is an explicit qualification mode for the fixed four-layout HIA field image.
It does not change the default selector or install the image in a Worker.

Run the original complete caller qualifier with `--with-object-fields` and a
completed matching-source `--cold-report`. It always retains all three original
groups: 11 component methods, 56 machine methods and 55 Core methods. Development
manifests and one-group runs cannot select this mode. The original tests, guards,
method identities, native object-unit observations and cleanup remain in force.

The component group continues to test the original object owner. For the two
original caller groups, the parent qualification process explicitly enters
`native_object_fields_scope` with the actual object bundle, independently built
field manifest and its exact digest. The observer wraps the selected owner's
actual native entry and records each returned mode, status and mapped-image
digest. It requires all four successful layout pairs in each caller group:
`(1, 24)`, `(2, 24)`, `(3, 64)` and `(4, 64)`. An attempted `struct.pack` target
through either original object CALL bridge fails the qualification. The fixed
field source, manifest, build receipt and image remain bound to the matching
cold compilation; the actual scope identity and unchanged input bytes are
retained in the final report.

The same flag composes with the existing explicit `--with-core-lowering`,
`--with-core-emitter` and `--with-byte-wrapper` choices. Each existing paired
family must still return real native steps in both original caller groups.

The new observation covers the two caller groups in the qualification process.
It does not promote subprocesses to field-native execution merely because they
inherit the original object selector. The existing installed-field test
separately exercises the actual field image and full ELF entry from an installed
sdist/wheel without checkout tools. Eighteen general object primitives and their
Python bridge remain outside the fixed field image. Neither result establishes
whole-native Core or production admission.

### Admission and result

The admission regression checks that unqualified development selections and
partial groups are rejected before creating an evidence directory. The complete
native run must additionally retain the original 122 method identities and
strict pass result, the actual cold/compiler/source identities, all original
object and paired-family observations, all four field layouts in each caller
group, no host packing attempt and stable actual field files. A prepared source
patch or a passing admission-only test is not a complete caller result.
