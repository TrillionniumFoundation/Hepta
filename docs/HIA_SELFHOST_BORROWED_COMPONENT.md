# Explicit native selfhost borrowed-byte component

This is a new development profile:
`hepta.hia.program.selfhost-borrowed-bytes-linux-x86_64.v1`.
Its four embedded native HIA stages compile primitive HIA source into a shared
library with explicit borrowed-byte exports. The ordinary scalar/default
compiler, its source, its capacities and its previous qualification are unchanged.
The component has no cold report and no whole-delivery qualification.

## Actual construction and observations

The retained 646696-byte native compiler
`cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`
constructed every new HIA component. The HIA packer then constructed the complete
1002389-byte executable
`33d71d71aad48664a0e065343ae12061b96140877fbfba5ee96e36e7044f94ae`.
Its complete bytes matched an independent fixed-template/image-concatenation
oracle. Every successful product byte came from the actual native packer call.

| Role | Native image bytes | Function/block/instruction counts for new source |
| --- | ---: | --- |
| Source projector | 38916 | 11 / 135 / 622 |
| Retained compiler | 646696 | Existing unchanged compiler |
| Borrowed export adapter | 118392 | 37 / 332 / 1536 |
| Retained shared linker | 197519 | Existing unchanged linker |
| Construction-only HIA packer | 21240 | Separate bounded source |

The fixed native transport is 690 bytes, preceded by a 176-byte ELF header. The
packer is a construction tool and is not a fifth runtime role. Source, request,
object, component image and complete executable bounds remain 1 MiB. Each native
component receives a 1 MiB workspace. The transport owns five disjoint 1 MiB
buffers plus 8192 bytes of input padding and metadata; it does not enlarge the
compiler's workspace or its function, block, instruction or call-stack limits.

The initial independent observations include eight source/Core tests and 160
actual native controls. The latter compile ten complete shared libraries through
the new coordinator, including all loan counts 1 through 8, 24-word mixed
register/stack arguments, all 84 mutable-overlap pairs across those counts, 24
late-argument extent/null/wrap refusals, exact u32 results, signed/boolean scalar
normalization, readonly overlap, adjacency, empty ranges and output canaries.
An internal owned-buffer allocation writes and reads a byte, releases its owner,
and returns/writes that byte through the real native libc import relocations.
Malformed source, invalid public signatures, unknown/duplicate/reserved names,
truncated or oversized requests, re-pinned transport modification and an
identical-byte replacement inode are refused. Host Core checking, assembly,
machine emission and linking entry points are patched to fail during successful
coordinator compilation controls.

These observations are component evidence. They do not promote this profile
into an existing cold/release record or prove every possible input correct.

## Native sequence and source ownership

The public executable reads a bounded binary request from standard input.
Its source must have the exact header below, with primitive version 6, 7, 8 or 9:

```text
hia-asm.v1 hepta.hia.program.v9 selfhost_borrowed_bytes
```

The HIA projector validates the request and copies every original body byte.
It changes the module label to `selfhost_elf` and prepends one fixed private
entry with the retained compiler's three-buffer signature. All user function
names and call attributes are preserved, including numeric `f0` names; the
compiler resolves them against actual complete names. The new profile reserves
the complete token `hia_private_borrowed_entry`. The projector scans with the
retained lexer's exact word classification and rejects that token anywhere in
the user body. User code therefore cannot call the injected entry or define it.
A longer distinct identifier is allowed. Escaped call identifiers remain outside
the retained scanner's admitted syntax.

The unchanged native compiler checks every projected function, including unused
private functions. Its existing total limits apply to the projection, so the
private entry consumes one function, one block, one instruction and its ordinary
Core-node/source-byte overhead. At most 127 user functions can fit; no limit is
silently raised to recover this overhead.

After a successful compilation, the fixed transport directly passes the same
request, object buffer and actual compiler workspace to the HIA adapter. It does
not clear or reconstruct that workspace. The adapter resolves public names by
complete bytes against the real function records, adjusts the known projection
offset, checks actual signatures and emits wrappers around their actual private
entry offsets. It preserves the compiled function code and its existing private
calls. It reconstructs the retained ELF symbol, string and import-relocation
layout using the HIA emitter helpers. A sizing pass precedes adapter output
mutation. The existing HIA shared linker then resolves the resulting object.
Only after the whole sequence succeeds does the transport publish stdout.

There is no host signature table, host machine emitter, host linker, callback
returning compiler state, source-hash semantic dispatch or runtime assembler.
The fixed assembly transport only owns Linux byte I/O, mmap regions, four calls
and cleanup. It is assembled during source authoring; the retained HIA packer
owns runtime container construction.

## Public borrowed ABI

An export has one u32 result, 1 through 8 `readbuf`/`mutbuf` parameters and optional
existing non-unit scalars, within the retained 16-parameter function limit.
Owned buffers, chains, unit parameters and resource results are refused at this
public boundary. Existing checked internal resource functions remain available.
This profile does not extend a scalar `exports(...)` declaration or a nominal
program contract.

Each loan expands in place to a native pointer and u64 length. Scalars preserve
their existing normalization rules. Every incoming register/stack word is saved
before guard scratch registers are used. The internal function still receives
its original 16-byte argument descriptors and packed call budget.

| RAX high 32 bits | Meaning |
| ---: | --- |
| 0 | Core executed; low 32 bits contain the complete u32 result |
| 1 | A loan length exceeds the export's declared extent |
| 2 | A nonempty loan has a null pointer |
| 3 | A nonempty pointer-plus-length range wraps u64 |
| 4 | Two nonempty ranges overlap and at least one is mutable |

The per-export extent is 1 through 1048576 bytes. Empty aliases and readonly
overlap remain admitted. Every error returns before the Core call and before
touching caller bytes. As in the existing byte ABI, native callers supply live,
correctly sized allocations; numeric guards do not authenticate arbitrary
addresses. The profile adds no termination or loop-step quota claim.

## Explicit construction and selection

Build in a new external directory using the exact retained native compiler:

```sh
python3 -B -m tools.build_hia_selfhost_borrowed \
  --compiler /absolute/current/B3.image.bin \
  --output /absolute/new/borrowed-build
```

The builder captures the current complete source manifest and all new inputs,
executes the actual native compilation/packing stages, compares the complete
container with its independent byte oracle, verifies terminal input/artifact
bytes and writes a separate explicit manifest. The manifest contains
`cold_report_sha256: null` and `whole_native_delivery_qualified: false`.

`hepta.hia_selfhost_borrowed_native.NativeBorrowedCompiler(manifest, sha256)` is an
explicit byte adapter. It validates the exact manifest and fixed transport,
embedded role identities, complete component source inventory, executed adapter
source and physical file identities. It executes sealed admitted bytes and
checks those identities again after the process. Its `compile(source_bytes,
exports_tuple)` method only serializes the request and returns the native shared
image. No environment default, fallback, ordinary CLI switch or production
registry is activated by this component.

Run independent source controls and the actual native qualification separately:

```sh
python3 -B -m unittest tests.test_hia_selfhost_borrowed -v
python3 -B -m tools.qualify_hia_selfhost_borrowed \
  --manifest /absolute/borrowed-build/manifest.json \
  --manifest-sha256 ACTUAL_MANIFEST_SHA256 \
  --output /absolute/new/borrowed-controls
```

Authoring verification uses `python3 -B -m tools.generate_hia_selfhost_borrowed
--check` and `python3 -B -m tools.generate_hia_selfhost_borrowed_coordinator
--author-output /absolute/new/author-check --check`. Neither author is part of
ordinary request execution.

## Installed component package

The Python/resource wheel copies all eight entries of the component's
`SOURCE_FILES` tuple into package-owned `hepta/_data` resources. This includes
the three new HIA sources, the fixed transport assembly, its complete JSON
template, the retained compiler/linker sources and the adapter source copy.
The original `agent_resources()` function is unchanged. The resource addition
does not register these inputs as an existing native/cold authority.

An independent optional wheel contains the exact operator-selected manifest
and the complete four-role executable under
`hepta/_data/native/selfhost_borrowed_bytes`. It owns no members of the base
wheel, so installing or removing it does not replace the base adapter or its
source data. Its wheel metadata declares the existing `hia-core==0.3.0`
dependency. This explicit profile needs the Python/resource form of that
package; its installed byte adapter still runs under Python.

Package a freshly built component without recompiling or changing its manifest:

```sh
python3 -B -m tools.package_hia_selfhost_borrowed \
  --manifest /absolute/borrowed-build/manifest.json \
  --manifest-sha256 ACTUAL_MANIFEST_SHA256 \
  --output /absolute/new/borrowed-component-wheel
```

The packager copies the captured immutable manifest and executable bytes,
verifies every wheel member and its complete RECORD, and rechecks physical
selection identities after writing. Its report preserves the actual four-role
and source pins. Packaging performs no native compilation and grants no cold
or whole-delivery qualification.

The installation qualifier builds the actual `setup.py` Python/resource wheel
in a private source stage, installs it and the optional data wheel through
`pip --no-index --no-deps --no-compile --target`, and makes that source stage
unavailable before execution. Fresh `python -I -B` children run with `PATH=""`.
They actually refuse authoring imports and allow only the ten declared
mechanical adapter dependencies. Both real shared products are compiled from
fixture source bytes through the installed four-role container.

```sh
python3 -B -m tools.qualify_hia_selfhost_borrowed_installed \
  --manifest /absolute/borrowed-build/manifest.json \
  --manifest-sha256 ACTUAL_MANIFEST_SHA256 \
  --output /absolute/new/borrowed-installed-controls
```

The installed controls cover a 4097-byte canary-preserving copy, full u32
results, eight loans and 24 mixed register/stack words, alias/null refusals
before caller writes, and actual native signature/profile refusals. Missing
packaged source and a changed native container are refused without fallback.
The observer checks all imported HIA package modules originate in the installed
package and compares every installed wheel member again after the controls.

An additional regression changes only the actual installed adapter source,
leaving its admitted package-data copy unchanged. The original component
accepted this mismatch. The adapter now compares its independently verified
executing-source digest directly with the manifest's adapter digest on every
selection check. A fresh process rejects the mismatch before any native call.
The corrected component was reconstructed by actual HIA calls and retains the
same 1002389-byte native executable identity reported above.

For installed use, locate the manifest as an explicit package resource and use
the digest provided with that exact component package:

```python
from importlib.resources import files
from pathlib import Path
from hepta.hia_selfhost_borrowed_native import NativeBorrowedCompiler

manifest = Path(str(files("hepta").joinpath(
    "_data/native/selfhost_borrowed_bytes/manifest.json")))
compiler = NativeBorrowedCompiler(manifest, "ACTUAL_OPERATOR_SELECTED_MANIFEST_SHA256")
shared_image = compiler.compile(source_bytes, (("copy_bytes", 1 << 20),))
```

The installed check is separate component evidence. Ordinary default commands,
typed/nominal public ABIs, existing cold records and the full native delivery
retain their independently declared scopes.
