# Explicit native author parameter liveness
The ordinary source author and default compiler remain unchanged. In developer
source tooling, document_native_liveness(manifest=..., manifest_sha256=...)
selects the fixed pure HIA author parameter-liveness worklist for all
original author functions. This is not a runtime selector. The original
complete Core verification before/after compaction, forwarding and constant
fold remain; selected invalid input/pin refuses rather than falling back.
An installed package exposes a pure plan_author_liveness(program, function=...,
manifest=..., manifest_sha256=...) for explicitly verified primitive Core.
It returns keep vectors and a scoped receipt, not a transformed program or
release authority.

Source 1f41f174e5a6da6f82c94c08d80cc0e504a8cbf36b694471cf71a8cb815d428b
and image 77109bd417bc4a5f35edb3eeb36de71338a372ce7e1426e2ecff184ab6309ddd
are immutable, previously qualified in #1963 using exact original admitted
#1953 B3 b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96.
The manifest schema is hepta.hia.author-liveness-native.v1, with exactly
source_sha256, compiler_sha256, image_sha256, image_path
(native-author-liveness-worklist.image.bin), and schema. Each explicit plan
rereads and checks source, manifest and image, independently checks actual
native loaded bytes and guarded output/workspace, checks the actual native queue as a reachability witness (root inclusion,
closure, earlier predecessors, queue inventory, exact CSR offsets and scratch
padding), and applies only the returned mask. No hosted fixed point or BFS
recomputation runs in selection; exact original reference comparison remains
separate developer qualification. Caps remain
4096 slots, 32768 direct uses, 32768 backwards arcs, 1MiB transport/scratch.
Host frames typed syntax and keeps original verifier/forwarding/fold; the
native owner computes roots and entire finite least fixed point. Neither
source nor installed package declares a candidate matching cold qualification
or native execution authority.
