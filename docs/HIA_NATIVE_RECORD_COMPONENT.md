# Native HIA VerifiedProgram record protocols

This component provides a real CPython `VerifiedProgram` heap type with two
slots and seven protocols controlled by a native HIA image. It does not execute
the original Python class or generated dataclass method bodies in the native
qualification lane. It is an additional component on the preserved
`9cd831f8d79410059ebf5cfe2821fcaa4a1e538b` source history.

The existing public import is not switched by this change. Program verification,
JSON graph decoding, report production, payload hash properties, state/pickle,
complete reflection, full traceback contents, allocation failures and full GC
scheduling still need their own admission before that import can be retired.
The command-only wheel remains separately qualified. Neither its success nor
this component's success admits a replacement for the complete Python API.

## Implementation boundary

`examples/hia_bootstrap/verified_record.hepta` owns operation selection, operand
selection, comparisons and branches, error continuation and temporary-reference
retirement. The generator authors this source; it is not used as an execution
substitute. The fixed current B3 compiles the source to a 62,854-byte native
image, SHA-256
`277f904b86804fd9193cdf584b99e356f0a317af733bb2518de7b9a73b9ee0d3`.

`hepta/native/verified_record_mechanical.c` supplies CPython object primitives,
a generic method binder/descriptor, and standard dataclass metadata. CPython's
own `type` construction creates the actual two-slot record, so the fields are
real Python references, with the existing mutable aliases, subclass identity
and CPython traversal/clearing behavior. Arbitrary field objects are not copied
into the native Value graph's more restricted closed-value universe.

| Protocol | HIA-owned behavior |
| --- | --- |
| `__init__` | Assign the first field, then the second, with the original partial-write behavior on failure. |
| `__eq__` | Use the selected interpreter's record comparison order, preserving arbitrary comparison results and truth conversion. |
| `__hash__` | Load both fields before hashing the actual tuple; retain original failures for unhashable fields. |
| `__repr__` | Resolve the class name, format fields in order, and preserve recursive-repr handling and temporary retirement. |
| `__setattr__` / `__delattr__` | Preserve frozen-field refusal and the original pre-slots class used by the generated setter's `super` path. |
| `canonical_json` | Retrieve the actual field and invoke its `decode("utf-8")` protocol, including arbitrary providers and their errors. |

CPython 3.14's generated equality differs from 3.12. In 3.14, a record compares
equal to itself without reading fields; two records containing the same NaN
object still compare unequal. Its last field comparison can return an arbitrary
object. The 3.12 profile uses the original tuple comparison. Both profiles are
explicit HIA branches and have actual native ABI controls.

The extension is a full-ABI GIL Linux x86-64 build for the admitted 3.12 and 3.14
profiles, not an abi3 or free-threaded artifact. The HIA image is linked into an
executable, nonwritable ELF segment. No RWX mapping is used by the product.

## Actual validation

The final ROG qualification used Python 3.14.4 built with GCC 15.2.0. It rebuilt
the HIA image with the fixed B3 and compared every image byte with the frozen
development image. The target extension is 102,384 bytes, SHA-256
`88ce3bc62ebeffe532d39002493694edbb51adeb346ff17f88538fa45201d166`.

The unchanged original class was extracted from the exact `hepta/hia_program.py`
source, SHA-256
`9ecd0fbdec86f5245d0dd7afeee94bfc1e7c55c2596f3bb7bea1077a2f5ba82d`.
The comparison gate checks 1,268 original/native pairs covering arbitrary
fields, aliases, subclass classes, cross-object cycles, finalization, NaN,
custom comparison results, reflected comparison, hash failures, descriptors,
recursive repr, frozen setters, partial initialization, argument failures and
decode providers. Profiling rejects any old dataclass body execution during a
native observation. The local 3.12.14 development comparison also passed all
1,268 pairs.

The separate ABI gate performed 512 actual native calls, including 28 successful
or error-continuation paths, failure at each emitted effect, 39 malformed or
short-buffer refusals and 14 literal queries. Requests, canaries and state
immutability on refusal were checked. Its contract requires disjoint source,
output and work buffers; it does not claim arbitrary overlapping-buffer support.

Ten additional isolated subprocesses reject attempts to instantiate, subclass,
copy or pickle the private mechanical method carrier. Every original object
case was rerun after that fix. All twelve frozen inputs, 949 retained harness
files and eight actually imported current-source files were unchanged before
and after the final target run. The provider PTY exited zero with a complete
199-byte archive, and the owner's final process scan was empty.

## Failures that led to corrections

The first authoring form used an incompatible buffer call; its original
generator is retained. The first native build refused the single large control
function. The final owner uses bounded per-protocol lookup functions. The first
C build also retained its `-Werror` formatting rejection.

The first object comparison exposed early argument retirement after a field
comparison raised. A Python traceback owns its method arguments, while a bare C
call did not. The carrier now adds an inert, never-executed CPython frame holding
the actual arguments before retiring temporaries. This fixes the measured
destructor event difference. It does not assert that native traceback code,
filenames, frames, or allocation-failure behavior are identical to the old body.

An independent review then exposed an uninitialized private carrier constructor.
The original isolated probes retained three successful empty constructions and
two SIGSEGV outcomes when an empty carrier's name was read. The type now forbids
external construction and rejects incompletely initialized mechanical entries.
The final target run includes the new ten-process refusal gate and the complete
original business comparison; the earlier successes do not substitute for it.

## Evidence and reproduction

`HIA_NATIVE_RECORD_QUALIFICATION.json` binds the eight qualified source files,
all compact evidence, exact input and output identities, and explicitly open
boundaries. `evidence/native_record/objects-v2.json.gz` contains the complete
685,533-byte object comparison report, not a summary. Its decoded SHA-256 is
`17234c4738b885ca84460db2512df12a8c20c023b68b725c9190720a72c9d8a9`.

The full target runs and development failures are retained at
`/home/qian-qi/hia-verified-record-retention-63dc-v1/complete-evidence.tar.xz`,
832,036 bytes, SHA-256
`7cca95ab365f893d08ab9d8298a4143b0738857c6006a3a08680f844ea3b02a3`.
All 117 archive members and the nested 148-member development archive were
independently decoded and checked on both the target and local reader.

From a complete checkout and a separately admitted native B3, use fresh output
directories:

```sh
python3.14 -B tools/qualify_hia_verified_record_build.py \
  --root "$PWD" --compiler /retained/B3.flat \
  --compiler-sha acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9 \
  --output /fresh/record-build
python3.14 -B tools/qualify_hia_verified_record_policy.py \
  --image /fresh/record-build/verified_record.image.bin --output /fresh/record-policy
python3.14 -B tools/qualify_hia_verified_record_objects.py \
  --source hepta/hia_program.py \
  --extension /fresh/record-build/_hia_verified_record_mechanical.cpython-314-x86_64-linux-gnu.so \
  --output /fresh/record-objects
python3.14 -B tools/qualify_hia_verified_record_private.py \
  --extension /fresh/record-build/_hia_verified_record_mechanical.cpython-314-x86_64-linux-gnu.so \
  --output /fresh/record-private
```

The retained target controller additionally checks the actual ROG interpreter,
original dataclasses source, exact historical helper checkout, owner exclusion
and the complete retained harness. Its fixed paths describe that historical
execution; reproduce them in an isolated checkout rather than changing the old
receipt or assuming a later helper HEAD has the same identity.
