# Native proof from the artifact depot

This Q2 component admits the current source-built public proof from a borrowed
artifact directory. It preserves the original image-relative Q1 domain in its
original implementation. The proof algorithm is unchanged: 16,146,940 bytes,
SHA-256 558c78e5578bc3b1be00a3591dc6b3f5988338e679d0593a496af9ce73a1f6b0.

## Native wire and ownership

The fixed six-word entry requires 131,072 output bytes and its own 8 MiB context.
Input is exactly 128 bytes with magic HIABPRQ2. Operation 0 takes the real artifact
directory FD at offset 16, in 0..INT32MAX. It uses F_DUPFD_CLOEXEC, verifies the
duplicate is a directory, and holds it until the fixed basename has been
captured, checked, sealed and checked again. No request provides a path, digest,
entry address or source directory. The self-contained proof requires no source
directory; reply offset 72 is always zero.

Operations retain the existing ownership meanings: 1 closes, 2 publishes a
strong borrow, 3 consumes the actual borrow triple at 24/32/40, and 4 retries
pending retirement. All other fields are zero except the operation-0 FD.
A live borrow blocks close. Stale or forged borrow tags do not consume anything.

The HIABPRR2 reply reports status at 8, state at 16, an actually delivered borrow
at 24/32/40 and the sealed proof FD at 48. Fields 80/88/96/104 are respectively
pending, known, consumed and physically retired; 112 is detail and 120 the
actual borrow count. Nonce 152 accompanies a delivered borrow. A consumed borrow
with pending retirement must never be dropped again; operation 4 completes its
native mapping retirement.

## Fixed catalog and composition

HIABPCQ2/HIABPCA2 selects only catalog ID 1. The artifact is the flat publication
hia-rank-public-proof.bin. Source length is zero. The component has four actual
algorithm leaves: resource policy, compiled catalog, stable-file policy and
one streaming SHA body. Both stable admission and the sealed-byte check call
that same SHA body. The qualified parent can instead bind resource and catalog
through the fixed mechanical holes to its sole stable and SHA bodies.

The resource bridge has no dynamic imports. Its 1,004 bytes are mechanically
assembled; the native call holes are policy 527, catalog 869, stable 876 and
SHA 883. The bridge rejects the old Q1 request domain before writing output.

## Actual qualification

The original compiler independently compiled the two new policies and the
packer twice with equal bytes. Native pack output equals the independent ELF
reference. Six packer refusal controls preserve output. Nine actual behavior
groups cover the original directory FD closing while native ownership remains,
two simultaneous borrows, busy close, stale tags, exact sealed bytes and seals,
invalid directory input, wrong digest, and eight no-write grammar controls.

Three groups use actual kernel failures in separate native caller threads:
getrandom EIO before borrow publication; munmap EIO after actual borrow
consumption; and close_range EIO with the sealed FD still owned. Each retains
the real ownership fact and completes through operation 4 without a repeated
drop or a fabricated retired flag.

This checkpoint qualifies this installation component. The final common BG
parent, its dual-directory initializer, NI4 child and full native release still
require their own complete integration gates.
