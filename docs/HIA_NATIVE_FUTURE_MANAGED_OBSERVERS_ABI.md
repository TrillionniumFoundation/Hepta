# Canonical Future managed observers

This component is a native private observer kernel. The public set, namedtuple
and generator factories are subsequent production adapters and are not qualified
by this component receipt.

The six-word entry uses the actual 256-byte initialized Future global context.
It captures Value from +72/+112/+120 and Future from +88. The Future resource
provider is obtained from the actual Value binding. No request supplies a code
pointer and no Value implementation is embedded.

HIABFO03 and HIABFO04 have a 128-byte header. Operations 0 (wait) and 1
(as_completed begin) carry count at 16, return condition at 24, optional timeout
Value at 32/40/48, followed by count canonical Future capabilities. HIABFO04
preserves the begin-time deadline. Operations 2 (next), 3 (member) and 4 (close)
carry the native observer handle at 16/24/32 and the member index at 40.

HIABFOR2 reports kind 1 wait, 2 iterator, 3 yielded Value, 4 exhaustion. The
capability at 24/32/40 is an observer handle or delivered external Value according
to that kind. Fields 48/56/64/72/80 contain done, pending, unique, selected and
index facts. known/consumed/local-pending are at 104/112/120; mapping/queue/unknown
are at 128/136/144 and primary delivery is at 152. A real exception capability
uses kind 200 and 72/80/88. Primary delivery is retained before cleanup is read.

Canonical resource acquisition retains an actual strong PIN before using the
borrowed factory/Future pair. Releases clear capabilities only after the exact
78 consumed fact. Mapping retirement is retried with 93; resource-queue pending
is preserved for the outer unlocked drain. FIRST_EXCEPTION uses is-not-None,
not truth conversion. The existing raw observer profiles are unchanged.

The runtime image contains two HIA algorithms, observers and original arithmetic,
plus the fixed mechanical bridge. The packer is a build-time HIA policy and does
not appear in the runtime leaf count. See the component receipt for actual byte
offsets and all 15 native cases and six original packer rejection controls.
