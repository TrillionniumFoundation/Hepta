# Native public Runtime.lease and GenerationLease checkpoint

This checkpoint adds public Value-based Lease acquisition and the call, enter,
and close methods to the installed Runtime owner. It also retires the Runtime's
strong generation-Info cache when public Lease.close actually retires that
generation. The original HIAGLOQ1 and private Value protocols retain their
existing domains.

## Public request and response

All calls use the existing six-word ABI and the same 2048-byte native owner
context. HIAGLOQ2 has a 64-byte header: operation at 8, body length at 16,
and zero words at 24 through 56. The fixed public owner entry receives no
callable address or context pointer in the request.

| Operation | Body | Effect |
| --- | --- | --- |
| 9 | HIAGLAQ1, Runtime Value triple at 8; 32 bytes | Create a real canonical class31 Lease Value with a strong edge to the actual Runtime Value |
| 10 | Empty | Retry an existing acquisition cleanup continuation |
| 11 | HIAGLCQ1, Lease/function/arguments Value triples at 8/32/56; 80 bytes | Invoke the actual native generation and return its scalar Value or a real exception Value |
| 12 | HIAGLLQ1, Lease Value triple at 8; 32 bytes | Close the Lease, reconcile generation Info against the actual post-close snapshot, and return real None |
| 13 | HIAGLLQ1, Lease Value triple at 8; 32 bytes | Enter the Lease and return a new strong reference to the same actual object |

The outer response retains HIAGLOR1. Its Value child is at 16384.
The additional HIAGLMR1 completion at 128 records ownership_known at 136,
pending at 144, primary_delivered at 152, disposition at 160
(1 return, 2 raise), and stage at 168. Methods 11 through 13 additionally
record owned_cleanup_count at 176 and cleanup offset 192 at 184.
Each 64-byte cleanup record contains the owned triple at 0, known at 24,
consumed at 32, pending at 40, mapping pending at 48 and resource queue
pending at 56. The old outer header still carries its original limited
cleanup fields. A delivered primary Value remains independently owned
even when a cleanup fact is pending.

## Ownership and lock order

Acquisition retains the actual Runtime Value through private 91, borrows its
real kind1 carrier through private 49, creates the real kind2 Lease carrier,
then captures it with Q08/48. A successful capture has Value object kind8
in the Value response; resource kind2 is checked through the real resource
protocol. The Lease's environment is the original Runtime Value.

The root mutex protects admission and guard accounting. It is released
before executing native generation code or draining Value finalizers.
Temporaries are released with deferred 78. The operation retains root72
until the actual unlocked 56 drain returns, then reacquires the root mutex
to release that guard. A failed capture after a native Lease was created
uses the actual resource finalizer and preserves unknown or pending
custody for operation 10.

Methods retain the actual Lease, function and arguments Values. They preserve
the original closed-before-function-before-arguments error order. Reported
errors are real canonical MultiversionRejected objects (class41) with actual
args tuples. Enter preserves object identity; close is idempotent; a closed
Lease retains its original Info object.

## Immediate prune scope

After the native Lease close succeeds, the owner captures the actual carrier
nonce and detached Runtime snapshot. It executes deferred Q14/66 with the
real retained Lease Value as A and an all-zero B. It verifies the actual
HIABVD01 trailer, releases the detached heap and FDs, releases temporaries,
and drains outside the root mutex before returning.

The direct retirement test first closes the Runtime through its existing
native carrier API while a public Lease remains live. The actual snapshot
still contains that generation. Public Lease.close then retires it: the
actual snapshot has no generations, the Runtime cache's Info tuple changes
from one member to zero before the call returns, and its ABI object identity
is unchanged. The closed Lease's Info remains the same actual object.

This is qualification of public Lease.close pruning. It does not qualify
all Runtime mutation wrappers, copy/deepcopy/exit methods, the final
independent sidecar combination, or the complete native release graph.

## Actual construction and verification

The native core contains 66 functions, 1531 compact blocks and 6751 operations.
The original 128-function, 1536-block and 8192-operation compiler limits
remain unchanged. The final candidate was compiled twice by the original
native compiler, packed by the original native HIA packer, compared with an
independent object, and linked by the native HIA linker.

The same final SO passed four acquisition groups, four method groups, and
the direct retirement/prune group. These cover canonical Lease and Runtime
identity, Info survival, 8-thread acquisition and method calls, actual foreign
Runtime finalizer queue recovery outside the root mutex, and real getrandom
EIO between native Lease creation and Value capture with compensation.
The exact artifact, source and report pins are in the companion JSON.

The checkpoint still contains the prior physical 48-input combined image,
including its historical BG and sidecar products. Recursive algorithm-leaf
qualification, the final shared catalog, final proof rebind and whole-product
qualification remain false. The independent sidecar and new BG/rank boundary
are separate work and are not attributed to these tests.
