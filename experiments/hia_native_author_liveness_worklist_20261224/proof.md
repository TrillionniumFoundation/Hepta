# Pure typed author parameter liveness: finite worklist equivalence
Scope: exact verified built-in typed parameter slots of one author function,
not arbitrary source or a new verifier. Host retains original complete Core
verifier before and after compaction. Host frames all direct syntactic uses,
every ordered actual/formal pair, resource/built-in types and entry status
without calculating liveness. Native determines roots and transitive closure.
Duplicate use records and transfer arcs are preserved, including cycles and
self edges; non-parameter operation outputs do not create parameter arcs.
Host independent original fixed point checks native returned bytes, not a
fallback result. Only actual native mask bytes drive the exact original keep
vectors and forwarding compactor.

For an original verified function let V be distinct block/parameter slots.
Root set R consists of entry params, every readbuf/mutbuf/buffer/chain
parameter, and each parameter directly referenced by any operation argument,
return value or branch condition. All operations, including unused,
effectful and trapping, are scanned. For each jump/branch ordered actual-to-formal
pair where the actual is a source-block parameter, put a directed backward
arc formal-to-actual. This is exactly the update relation in the original
repeated scan. Built-in author domain excludes compound parameter types rather
than changing the original generic algorithm; any outside-scope selected
input refuses and original default remains unchanged.

Frame input lengths are capped before arithmetic: n<=4096, u,m<=32768,
source<=1MiB and exact 40+16*(n+u+m). All slot type/entry fields, direct-use
indices/classes and nondecreasing arc pair order/indices are verified before
any mutable write; output capacity 32+n..1MiB, workspace
8*(2*n+1)..1MiB verified afterward, still before writes. All arithmetic
fits unsigned 64 bits. Each offset[i] is the lower bound of i in sorted
arc source indices: the guarded j<m check short-circuits any load at end,
and the monotone j scan yields offset[n]=m because all sources<n. Offsets
occupy words n..2n, disjoint from queue words 0..n-1.

Native seeds exactly R, marking a slot before enqueuing, so no slot can be
queued twice. Invariant: live is exactly the queued set, every queued slot
is reachable from R, 0<=head<=tail<=n, each processed source has had all
its arcs visited, and every visited arc from a live source has a live
destination. If an unseen destination is visited, it is reachable, so
mark/enqueue preserves the invariant and tail<n before the write. Queue
words are read only when head<tail. Each arc read lies in the exact
validated CSR span; each source/destination index lies in 0..n-1; every
output mask and queue write is in its validated extent. Empty V has no
roots/arcs, returns a valid empty mask, with offset[0]=0. Propagation
terminates after at most n pops (and at most m traversed arcs). At termination
all roots are live and live is closed under every reachable outgoing arc.
By invariant live is a subset of reachability; closure gives the reverse
inclusion by induction on path length. Thus native returns exactly the least
fixed point of R and this arc relation. The original repeated monotone
set scan starts at R, adds only edge-reachable params, and terminates at
a closed set, so its least fixed point is identical independent of
scan order. Unrooted cycles remain dead, rooted cycles are retained wholly
where reachable. Duplicate arcs/uses do not alter membership or cause
duplicate queue writes.

The selected candidate replaces only original liveness fixed-point block
with actual native mask call; original keep-index application, simultaneous
ordered-edge substitutions, terminal/forwarding-cycle retention, operations
and complete before/after Core verifier remain. Full original current
uncompacted author is compared before and after compact and fold, and
complete rendered source must coincide byte-for-byte with frozen author.
The original compiler/default/authority remain unchanged; no native claim
for host framing, original verifier, original forwarding rewrite, or entire
source-author pipeline.
