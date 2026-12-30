# Artifact delivery process ABI v1

This document defines the first implemented HIADCTL1 process entry. Earlier
source-filter and release-owner predicates specified the note shape only.
They did not define a request layout or implement a callable control entry.
The existing four-argument CLI continues to use the same HIA publication,
verification, withdrawal and store policies.

## Executable declaration

The Linux x86-64 image has an ELF entry at 0x400160, three program headers,
a 120-byte HIADELIV note at file offset 232 and a 96-byte descriptor at 256.
The descriptor contains twelve little-endian u64 words:

| Word | Meaning |
| --- | --- |
| 0 | HIADCTL1 |
| 1 | ABI version 1 |
| 2 | Ordinary process entry, 0x400160 |
| 3 | Distinct control process entry, within this executable image |
| 4 | Request header word count, 16 |
| 5 | Request header bytes, 128 |
| 6 | Result bytes, 96 |
| 7 | Path-view record bytes, 24 |
| 8–9 | Reserved, zero |
| 10 | Supported operation bits, 63; bit n enables operation n+1 |
| 11 | Reserved, zero |

The control address names a Linux process entry expecting the initial process
stack, not a SysV callable function. The supported ordinary invocation is
hia-artifact --hia-control-v1; it dispatches to that exact entry without
rewriting the ELF header. The retained source-filter and release-owner
validators check the complete note and executable extent. A structurally valid
note alone does not establish correct execution.

## Request and borrowed descriptors

File descriptor 0 supplies the complete request. It must be an anonymous
regular memory file with mode 0600, current effective uid, link count zero and
all four WRITE, GROW, SHRINK and SEAL seals. It is mapped read-only. All integers
are unsigned little-endian 64-bit values.

| Byte offset | Field |
| --- | --- |
| 0 | HIADREQ1 |
| 8 | Version 1 |
| 16 | Operation number 1–6 |
| 24 | Expected direct parent PID, 2–2147483647 |
| 32 | Absolute CLOCK_MONOTONIC deadline in nanoseconds, 1–INT64_MAX |
| 40 | Payload descriptor; zero for operations 3 and 5 |
| 48 | Output descriptor |
| 56 | Result descriptor |
| 64 | Path-view count, exactly 3 |
| 72–120 | Seven reserved zero words |

Three records follow, each containing (role, offset, length). Roles are 1
for stage or store directory, 2 for destination or digest, and 3 for the
explicit working directory. Their bytes start at offset 200 and are contiguous
in that order. Each length is at most 131071. No NUL, gap, overlap or trailing
bytes are accepted. The working directory is nonempty and absolute. Paths
are POSIX byte strings; no ambient conversation or agent state supplies them.

The payload, output and result descriptors are at least 3 and numerically
distinct. For operations 1, 2, 4 and 6, payload is another sealed anonymous
0600 memory file owned by the current effective uid. The output and result are
distinct empty, unsealed anonymous 0600 memory files, writable without
O_APPEND or O_PATH. Their device/inode pair must differ. File offset changes
are not part of the ABI: payload reads and output/result writes use explicit
offsets and leave the parent's borrowed file positions unchanged.

The process does not own the caller's descriptors. Its inherited descriptor
references, mappings, timer and signal disposition are released on process
exit. The request is unmapped after HIA validation and translation. No shell
or child helper is used by the executable.

## Operation semantics and effects

| Operation | Existing policy | Payload | Stage field | Destination field |
| --- | --- | --- | --- | --- |
| 1 | publish | Required, nonempty | Staged artifact | New destination |
| 2 | verify | Required, nonempty | Staged artifact | Existing publication |
| 3 | withdraw | Absent | Owned stage | Candidate owned link |
| 4 | store-put | Required; empty permitted | Private store directory | Dash |
| 5 | store-get | Absent | Private store directory | 64 lowercase hex digest bytes |
| 6 | store-hash | Required; empty permitted | Explicit ignored path | Explicit ignored path |

The HIA request parser deterministically translates these fields into the
existing command/path policy wire. The old lexical path normalization, exact
byte comparisons, inode ownership checks, no-replace linking, SHA generation,
store deduplication, fsync and owned-link cleanup stay in that policy. Store
inputs retain the existing 64-MiB quota. Publication and verification do not
introduce a new fixed payload quota.

Output contains the same bytes as the old CLI: JSON publication/store
receipts, JSON withdrawal result, or raw store-get bytes. External filesystem
effects remain explicit and identical to the corresponding operation. A
successful return does not imply future immutability of an externally
writable pathname.

Before filesystem effects, the process checks its direct parent and absolute
deadline, validates all transport descriptors, installs child-local
PR_SET_PDEATHSIG(SIGKILL), rechecks the parent and time, and arms an absolute
CLOCK_MONOTONIC timer delivering SIGKILL. A final check precedes dispatch.
Termination may interrupt an operation after some filesystem effects; the
caller must use the existing verify/owned-withdrawal recovery procedure.
A killed process cannot issue a complete result. The result itself is an
observation, not durable authorization or a substitute for the ordinary
release-owner receipt.

## Result and failure

Once transport admission completes, an ordinary exit attempts to write
exactly 96 bytes to the result descriptor using pwrite:

| Byte offset | Field |
| --- | --- |
| 0 | HIADRS01 |
| 8 | Version 1 |
| 16 | Operation |
| 24 | Operation exit status |
| 32 | Number of confirmed output bytes |
| 40 | Observed content extent |
| 48–79 | SHA-256 bytes when the digest-valid field is 1; otherwise zero |
| 80 | Digest-valid, zero or one |
| 88 | Reserved zero |

The digest-valid field is set only after the existing HIA SHA kernel has
returned a complete digest. It is zero for withdrawal and failures before
hashing. Malformed requests or transports are refused before operation
effects and without a result. Failure while writing the result exits 15;
the caller must require the complete extent and consistent exit status.
No short output, absent result, or killed process is promoted to success.

The existing statuses remain: 0 success, 10 identity/type rejection,
11 bytes/extent rejection, 12 metadata/identity change, 14 link failure,
15 I/O failure, 16 invalid request/policy input, 17 store quota rejection,
64 invalid process invocation. Arithmetic and bounds are explicit in the
HIA parser. Unsupported ABI versions and reserved fields are refused.

## Validation scope

The descriptor controls invoke the actual retained HIA source-filter predicate
on generated bytes and corrupted/truncated controls. Native controls build
fresh development kernels using the original test fixture, execute all six
operations and examine actual descriptor, byte, inode and deadline behavior.
The complete original publication, kernel and public-route suites remain
unchanged. These component tests do not replace a new matching-source cold
qualification or the complete Core/Runtime installation and consumer matrix.
