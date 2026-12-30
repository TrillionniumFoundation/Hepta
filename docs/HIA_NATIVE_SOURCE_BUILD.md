# Native HIA source-bundle builder

`hia-source-build build` consumes an entire `HIAREL01` assembly source bundle on
standard input, within the retained qualified selfhost compiler profile. The
checked HIA policy admits every member before compiling any member,
then requests actual compilation by the embedded HIA compiler. It serializes
each original source and its produced image into a new `HIAREL01` bundle. The
first standard-output write occurs after every compilation and serialization
has succeeded. The runtime opens no files and runs no child programs.

`hia-source-build sources` accepts the release owner's explicit `HIANAM01`
request: an eight-byte magic and 64-bit member count, followed by 64-bit name
and source lengths and the exact name/source bytes for each member. The checked
policy admits the complete group, sorts aliases bytewise, and emits the same
source-and-image `HIAREL01` result format. Source and count limits match `build`.
Duplicate aliases, path components, wrong suffixes, inconsistent lengths, and
trailing bytes fail before stdout publication.

`hia-source-build compile` accepts one nonempty raw assembly source of at most
1 MiB and emits its compiler image. The same embedded compiler, result checks,
and 1 MiB compiler workspace apply. Compilation failure emits no stdout.

`hia-source-build pack` constructs a standalone executable with the checked HIA
ELF packer. It accepts exactly the three image roles below, or exactly their
three sources plus three images in any order:

| Source role | Image role |
| --- | --- |
| `source_build_policy.hepta` | `source_build_policy.hepta.bin` |
| `selfhost.hepta` | `selfhost.hepta.bin` |
| `source_build_packer.hepta` | `source_build_packer.hepta.bin` |

For a six-member source kit, the currently embedded trusted compiler recompiles
all three sources and the HIA policy compares each produced image byte for byte
with its corresponding supplied image. A mismatch prevents publication. No
input image is executed to check identity. A three-image package deliberately
has no source-identity claim: it copies the explicitly selected opaque images
into an ELF without executing them. Packaging a machine image does not qualify
its semantics or authorize its later execution.

## Retained boundaries

The `build` and `pack` commands use the existing release package envelope: a 24-byte little-endian
header `(HIAREL01, member_count, 0)`, then a 24-byte header
`(name_bytes, mode, payload_bytes)` and exact name/payload bytes for each member.
Names are ASCII `[A-Za-z0-9][A-Za-z0-9._-]*`, have no directory components, and
are unique. Every mode is `0400`. Build accepts 1–128 sources, each named with
the exact `.hepta` suffix and a name of at most 123 bytes. It appends `.bin` to
image names, preserving the installer's 127-byte limit and 256-member ceiling.

Every source and image has a nonzero extent of at most 1 MiB. Input and output
bundles are at most 64 MiB. The embedded compiler retains its qualified assembly
language, instruction, function, frame, source, image and workspace boundaries.
The common `.hepta` extension also names JSON Core documents elsewhere in the
project; this builder does not add a JSON frontend to the assembly compiler.
An actual valid JSON Core `.hepta` fixture is checked by the Core verifier and
then supplied to this builder in the tests: the assembly compiler refuses it
with exit 18, with no partial result even after an earlier member compiled.

`tools/qualify_hia_selfhost.py::compile_stage` uses a 1 MiB output and a 1 MiB
workspace. This standalone transport uses the same sizes and clears the entire
compiler workspace before each call. The input package becomes read-only after
EOF. Compiler output occupies a separate 1 MiB region inside the policy arena;
input, output, policy, pack frame and compiler workspace never overlap during a
call. The release composer retains three objects; the member filter accepts
groups of two through four sources and retains all their compiled objects until
framing. The shared transport therefore reserves four additional 1 MiB
saved-object slots and a four-image frame. The active compiler result remains
separate while each object is copied into retained storage. Neither this scratch
allocation nor the frame increases any compiler input, image, instruction, or
workspace limit. This explicit transport layout requires 144,781,312 bytes
(138 MiB + 76 KiB):

| Region | Offset | Extent |
| --- | ---: | ---: |
| Arguments and syscall metadata | 0 | 4 KiB |
| Policy state, member table, compiler result and four saved objects | 4,096 | 5 MiB + 64 KiB |
| Compiler workspace | 5,312,512 | 1 MiB |
| Four-image pack frame | 6,361,088 | 4 MiB + 4 KiB |
| Deferred output | 10,559,488 | 64 MiB |
| Captured input and oversize guard | 77,668,352 | 64 MiB + 4 KiB |

Every region boundary is page aligned. Within policy workspace, the compiler
result occupies `[65536, 1114112)` and retained objects occupy
`[1114112, 5308416)`. The composer uses three fixed 1 MiB slots in that retained
region. The member filter stores up to four variable-length objects backwards
from the workspace end, checking the active-result boundary before each copy.
All retained objects remain live through frame construction; the separate
compiler workspace can be reused by the packer only after compilation has
finished. The largest four-object frame has four 1 MiB images and at most
48 header bytes, within the unchanged 4 KiB framing allowance. Existing policy
and packer-specific refusals remain in force, including status 17 for an
undersized policy workspace or frame.

The release and Worker DAGs select the shared template for plan, inventory,
manifest, continuation, identity, capsule, entry-binding and native-filter
policies as well as these two object-retaining policies. Each native process
owns its mapping; these policy invocations do not retain objects in another
process's arena. Their own input, output and workspace checks still apply.
The declared entry minimum alone is not a proof of every internal memory
access. The allocation above follows the live object regions and keeps the
compiler's independently bounded workspace separate from them.

Member-group admission first rejects an input shorter than 24 bytes before
reading its tag. A complete group tag then reaches the group workspace check,
so the old 4,259,840-byte arena returns 17 even for an otherwise valid group.
After packing, a successful group publication contains the complete ELF,
the original-order compiled objects, and an `HIAOBJS1` footer with the ELF
length, every object length and the object count. The full byte sequence is
part of the product; validation must not discard its object tail.

The ELF has one readable/executable load segment and a non-executable stack.
No writable/executable mapping is made. Input images are not mapped or called.
The fixed Linux x86-64 adapter performs only argument copying, anonymous mapping,
read-only protection, stdin/stdout transport, calls to embedded HIA entrypoints,
SIGPIPE handling and process exit. HIA owns the command, member, phase, compiler
result, pair identity, capacity and serialization decisions.

## Failure and custody

Policy failures poison the retained native invocation state. Exit 16 means an
argument, envelope, name, mode or phase refusal; 17 means the bounded input or
output does not fit; 18 means compilation or packing failed; 19 means a supplied
source/image pair differs; 15 means a kernel transport failure. Admission,
compile, identity and capacity failures leave stdout empty even after earlier
members compiled successfully. The process creates no files. An I/O error while
the final byte stream is being written can expose a prefix to the output device;
callers needing atomic filesystem publication should use the existing native
release installer's staged publication protocol.

`tools/build_hia_source_build.py` is an explicit hosted bootstrap and code-custody
tool. It requires the actual current complete cold qualification before creating
its output directory. It compiles the policy and packer with a captured compiler
image, checks actual call receipts including the compiler/image identity, source
hash/size, strict integer return/produced sizes, produced hash, unchanged source
and empty forbidden-module list, then rechecks the complete cold/source/image
inputs before publishing the final executable. Its native source-kit checks run
from a sealed executable descriptor, preventing a temporary pathname replacement
from selecting another program. Final publication writes captured executable
bytes to an `O_TMPFILE` anonymous inode and links that retained descriptor into a
captured destination directory without replacing an existing entry. It never
selects code by a replaceable staging pathname. The native-produced source kit is also passed as captured bytes to this
publication function. It receives its own retained anonymous descriptor and
`0400` no-replace link. The success receipt is emitted after both published
files have been read back through their descriptors; it records each actual
device, inode, mode, size and hash. The executable remains `0500`. Publication/receipt failure withdraws only entries still
bound to the invocation's own inode. This bootstrap publication requires Linux
`O_TMPFILE` support on the output filesystem and fails closed without it.
The published source kit is produced by the native builder, and native repacking
must reproduce the captured executable.

The bootstrap's Python generator, assembler, cold gate and receipt checks remain
declared host boundaries. The generated ELF has no Python, libc, source-generator,
assembler, external compiler, import path, current-directory or executable-name
dependency. This component closes native compilation of a supplied assembly
source bundle and native self-repacking. It does not establish whole-project
native delivery, rewrite the public frontend, replace the remaining nominal
normalization bridges, or justify removal of the retained reference tools.

## Validation and integration

`tests.test_hia_source_build` contains complete source regeneration checks,
independent HIA VM policy/ELF byte oracles, strict receipt refusal controls, actual
B0/B1/B2/B3 development compilation, actual native two-round self-rebuilds,
changed-compiler-source causality (`M1 != M2 == M3`), source/image mismatch
refusals, max-name/member/source/image boundaries, a real late output-capacity
failure after many successful compilations, copied-executable/empty-PATH and
syscall observations, real private-path substitution at the publication syscall,
publication collision/receipt rollback, malformed input and kernel I/O failures.
The write-failure controls separately exercise `/dev/full` before any output and
an actual pipe receiver that reads a prefix then closes, with strace confirming
the following `EPIPE` and authoritative exit 15.

`HEPTA_HIA_SOURCE_BUILD_COLD_REPORT` selects the real strict builder and a new
independent output directory. It always takes precedence over any development
manifest. A development manifest must bind current exact source bytes and the
exact standalone ELF image composition; it is explicitly recorded as development
evidence and cannot substitute for cold qualification.

The policy and packer are generated from the current source-builder author.
The release composer is the primary HIA source
`examples/hia_bootstrap/source_release_kit.hepta`. Its three saved-object slots
fit within the shared four-object workspace, and its complete ELF-template
check matches this declared transport layout. The
current cold contract includes every source and test needed for this path;
changes to these inputs require a fresh same-source cold qualification.

`tests.test_hia_source_release_kit` covers the actual three-object composition,
complete ELF output, malformed input and phase refusals, source/image causality,
and the distinction between an object being packaged and the embedded packer
that performs packaging. The release member, stage, and compiler-manifest
programs are described in `docs/HIA_NATIVE_RELEASE_METADATA.md`.

`tests.test_hia_source_filter_workspace` additionally checks the actual first
member and all current four-source member groups, complete publication bytes
against independent compilation, packing and object-footer construction, retained-object lifetimes, frame
capacity refusals, and the original 4,259,840-byte transport's status-17 refusal.

The v67 integration additionally validates a normal captured sourcekit/executable
publication: it reads the two actual files and receipt, checks their inode, mode,
size and complete hashes, and uses the published executable to repack the
published kit back to identical ELF bytes. This is a positive product-integrity
control. It does not claim an observed sourcekit substitution counterexample.
The private publisher retains its original three positional arguments; the
sourcekit is an optional keyword for existing executable-only test callers.

## Optional bootstrap with a standalone HIA compiler

Supply both `--native-compiler /absolute/path/to/compiler` and
`--native-compiler-sha256 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`
to `tools/build_hia_source_build.py` alongside the mandatory cold report and
flat compiler. This selection admits only the reviewed Linux x86-64
executable compiler. The ordinary cold gate and its eleven checks run
first. The executable compiler must reproduce itself and the matching flat
compiler, which are distinct artifacts. This route requires no existing
source builder, Python compiler or packer subprocess, assembler or linker.

The executable compiler builds the checked-in `source_build_bootstrap.hepta`.
This HIA program prepares the two executable-profile sources, the three
length-prefixed roles, the complete assembly bundle and the packer frame.
The selected compiler emits the original policy, compiler and packer bodies.
An executable profile of the HIA packer emits the first source builder.
All executable inputs are pinned before use. Each bootstrap command has
an empty PATH, a sealed descriptor, the 1 MiB CLI bounds and a 20 second
timeout. The original builder then performs its existing six-member rebuild
and identity-checking repack under the original limits. Source, executable,
kit and cold identity checks precede descriptor-bound publication.

The optional `native_bootstrap` receipt records each actual command. Its
bootstrap command records describe native stdin/stdout execution and do
not assert flat-image ABI observations. Python retains cold admission,
transport, readback, receipt handling and publication. The source authoring
generator is outside the construction path. The operation leaves all
activation and delivery decisions to the original owners.

Run the existing source builder suite with the cold-report variable and
both `HEPTA_HIA_SOURCE_BUILD_NATIVE_COMPILER` and
`HEPTA_HIA_SOURCE_BUILD_NATIVE_COMPILER_SHA256` to use this selection.
The standalone generator and independent VM controls are in
`tests.test_hia_source_build_bootstrap`.

## Optional native source envelopes

With the pin pair above, pass `--native-source-envelope` when building
the source builder. The executable compiler also compiles the reviewed
`source_envelope.hepta` command. Its exact bytes and receipt travel in
the descriptor-published `hepta.hia.source-build-bootstrap.v2` build
record. Pin that record through the original source-builder manifest
options to select this route. Without the flag the builder still emits
its original v1 record. V1 cannot carry an envelope command.

The selected CLI companions, machine encoder, installer and selector
send their original assembly bytes to a sealed HIA executable. HIA
writes the lengths, labels, modes, headers and bodies of all six source
bundle formats. Python transports the requests, checks every result
against the original payloads and validates admission, executable
identity and publication as before. The installer's release-pack batches
still require `--native-pack`. Per-command input and output on this
additional path are each capped at 1 MiB, including framing. The general
builder's original member and aggregate limits do not change. Missing,
changed, oversized or malformed selected inputs fail without a hosted
framing retry. This does not change activation or release authorization.

Use `python3 -m unittest tests.test_hia_source_envelope` for regeneration,
independent wire comparisons, input rejection and short-buffer checks.

## Native runtime manifests

Add `--native-runtime-manifest` alongside `--native-source-envelope` and
the executable compiler pin pair to issue a v3 builder record. The compiler
emits two more pinned standalone commands. One has the body of the original
HIA SHA-256 program. The second converts binary digests and a role tag into
the exact CLI control, CLI format, CLI bundle and machine-encoding JSON
formats used by the existing runtime loaders. Their schemas and selectors
are unchanged.

For this explicit selection, each source, image and compiler is hashed
inside sealed native processes. HIA also hashes the actual generated CLI
control and format manifests before writing the bundle. The host independently
verifies every digest and the exact canonical ASCII grammar, then rechecks
source custody and command evidence around no-replace publication. The
consumable root manifest is last. A failed command has no hosted generation
retry. The private `native-runtime-manifest` directory retains command
outputs, errors and a receipt. A successful receipt records verification
before publication and grants no activation authority.

The v1 and v2 builds retain their original hosted runtime JSON writers.
The selected v3 route still uses hosted diagnostic JSON, staging, validation
and publication. Run `python3 -m unittest tests.test_hia_runtime_manifest`
to compare the generated programs, original digest body, JSON bytes and
refusal behavior.
