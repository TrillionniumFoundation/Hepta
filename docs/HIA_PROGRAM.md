# HIA Core programs and Agent interfaces

HIA is typed assembly and Core IR with explicit resource rules. The native
Core verifier admits the actual immutable program bytes. A caller's hash,
producer or proof claim does not replace that verification.

This is the Core-only product. No high-level parser, source checker, source
lowering or migration compatibility route is provided. Existing separately held
historical evidence does not qualify this source tree.

## Program structure

A primitive JSON document declares a versioned `hepta.hia.program.v1` through
`hepta.hia.program.v8` schema, module and functions. Each function declares named
parameters, result types, effects, an entry block and its complete block set.
Each block declares `id`, typed `params`, ordered `ops` and a `term`. Operations
name their arguments, typed output values and explicit attributes. Entry block
parameters repeat the exact function signature. Branch arguments must match the
target block's parameter types and order. Use the local opcode catalog and actual
verifier for the complete version-specific vocabulary and diagnostics.

Names identify values and blocks; they are not machine addresses. Duplicate or
unbound definitions, malformed edges and incorrect calls/results are rejected.
Do not infer a newer schema merely because an older payload happens to contain
newer fields. Explicit schema/profile admission remains required.

## Core type and effect safety

The Core verifier checks scalar widths, opcode operand/result types, function
signatures, control-flow argument agreement, versioned capabilities and declared
effects. Arithmetic wrapping and checked operations are distinct instructions;
checked failures and traps are observable, not an optimizer's permission to
invent a value. Calls and returns preserve complete ordered result tuples.

Buffers and resource operations retain their actual ownership and borrowing
rules. An owner cannot be silently copied, leaked, used after a move/drop or
conflicted with an active loan. Access permissions, initialized ranges, dynamic
bounds, mutation rights, loan endings and branch/loop resource agreement remain
mandatory. A static verifier result is not a promise that an allocator or an
external resource will succeed at runtime.

Primitive v8 returned loans use an explicit function `return_loans` contract.
Returned origins must be the declared original formal resources; a borrowed
result cannot be used to extend an unowned local allocation's lifetime. Distinct
read/mutable contracts and outstanding loans remain checked across calls and
control-flow joins. The authoritative rules are the current Core verifier and
its unchanged resource/control-flow regression tests, not a producer's metadata.

Structural composite inputs use their admitted Core normalization path and
must be normalized and reverified. They are not accepted automatically by a
narrower native byte/JSON/compiler profile. Unsupported representation or capacity is a
refusal; it must not silently select a different ABI or a deleted frontend.

## Execution and compiler boundaries

The self-hosted HIA compiler accepts an explicit bounded assembly profile.
The native Core JSON frontend emits assembly for that compiler. Native builds
bind exact source, compiler and image identities. Descriptor custody, memory
mapping, kernel and hardware behavior remain part of the execution boundary.
An admitted native image executes machine code and is not an isolation sandbox.

Independent reference execution supplies observations under the selected
workload, step, call, allocation and resource limits. Reference observations and
candidate machine-code execution remain separate inputs to verification.
Scalar interpretation, resource ownership, allocation and cleanup each retain
their declared contracts; a scalar component result does not establish the
complete runtime's acceptance.

The native `hia-native` stdio application implements `capabilities`, `verify`,
`compile`, `render-assembly`, `assemble`, `check-assembly` and `catalog`.
Build-time `flat`, `elf` and `exec` profile selection is explicit. These commands
run through native HIA images and retain their input, node, depth, output and
process limits. Agent storage, leases and runtime orchestration use their
corresponding installed native products and admitted profiles.

The separate native `hia-normalize-core` filter verifies a complete primitive
Core v1-v8 document and emits canonical sorted JSON on stdout. Composite
normalization and file publication have separate admitted interfaces. A caller
must not infer support for those interfaces from primitive normalization alone.

The installed `hia` command exposes the public Core CLI. Use `hia --help` and
command help from that installation. No high-level `hepta` source language or
source migration command is part of this distribution. The native build and
installation commands are documented in the [README](../README.md).

## Agent editing and identities

Discovery uses `hia_describe` and `hia_read`. Copy the actual returned profile,
catalog and artifact references; one digest's spelling does not authorize it to
stand in for a different identity. Each request's declared schema, source bytes,
revision and administrator pins are independently checked by its actual owner.

Editing is snapshot-bound. Queries identify an actual verified source window,
function, block, value and editable fields. Apply operations must match that
query and current source; stale snapshots or invalid edits publish no replacement
program. Accepted edits undergo complete Core verification, not only a local
syntax check. Output publication retains descriptor identity and no-symlink
protections. An unknown operation outcome is not permission to replay a mutation
under a new identity.

The explicitly selected native scalar identity kernel checks canonical u64
strings and lowercase SHA-256 grammar. It does not compute hashes, authorize a
request, validate a complete JSON schema or persist an edit. Selected missing or
tampered images/sources fail closed; no numeric/regex fallback is allowed under
that selector.

## Native installation and acceptance

The native release package carries its programs, companion images, discovery
documents and source identity bindings. `hia-release` installs and verifies the
package; `hia-worker-install` constructs the Worker, controller and local Service
from the matching source, cold report and package. Installed entries capture
and verify their own immutable configuration and roles.

Store transactions, journaling, artifact publication, generation leases and
recovery are implemented by their native HIA owners. Linux process and file
mechanisms, OpenSSH, and systemd remain explicit host dependencies where their
interfaces require them. Public LLVM compilation additionally requires the
admitted Clang installation described in the [README](../README.md).

Acceptance records must identify the exact source, complete cold run, ordinary
release, installed rebuild, public interfaces and active installation. Results
for individual components do not substitute for those records. The selected
release and its actual acceptance evidence are recorded in
[CURRENT.md](CURRENT.md).

## Installed distribution boundary

The seven native stdio commands above belong to their admitted native images.
The separately built `agent-extended-v1` distribution retains hosted Core tools
and its explicitly selected Typed, leaf and ARM interfaces. The canonical
`native-c703-v1` catalog has its own closed interfaces. Neither source format nor
requested target selects another installed catalog. Consult the actual
installation's capabilities and [fixed profile](HIA_AGENT_INSTALLED_CONTRACT_PROFILES.md).

Classic hosted cold and canonical native cold have different source authorities
and reports. Complete acceptance requires each distribution's own frozen source,
normal generation, installation and applicable gates.
