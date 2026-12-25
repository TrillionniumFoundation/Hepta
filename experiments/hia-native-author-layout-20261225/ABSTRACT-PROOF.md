# Bounded abstract ordered layout invariant

For closed original owner state, let slot(v)=v+1, block(b)=b+1, and
s=serial+1. Prior allocated SSA slots are strictly below s; aliases in
the ordered live env are allowed. Its key encoding is injective and
retains insertion order. Assume immutable, disjoint input/output/workspace
regions for each invocation.

Validate n,q <=256 before computing 64+24*n+8*q. Validate exact extent,
types, opaque keys, existing slots below s where relevant, unique env
keys, and requested keys. Lookup's loop invariant at i is: the scanned
prefix does not contain the requested key unless the function has already
returned its one-based row index. Uniqueness guarantees the result maps
to exactly the intended immutable slot/type. On absence it returns zero.

Fresh invariant after i writes: the ordered output prefix contains
(key_j,s+j,type_j) for j<i. All generated slots are distinct and are in
[s,s+n), hence disjoint from every pre-existing slot below s. The native
precondition n<=2049-s bounds the largest emitted slot by 2048, with
next s+n<=2049. Block count<256 is required; new block ID is count+1
and updated block count increments exactly once. For empty env, s
does not change, including the valid exhausted sentinel s=2049.
The host maps opaque names and type codes back without choosing IDs.

Jump validates every supplied request key before any write. The second
lookup uses the unchanged input and thus returns the same exact row.
It emits those rows in request order, including repeated or subset
keys, leaves next s and block count unchanged and returns the existing
target. It creates no SSA slot. Param simply projects the requested
slot/type and neutral context; value emits s and advances by one when
s<=2048, without block context. Those two irrelevant contexts were not
recorded and are explicitly zero/reserved, not reconstructed.

All refusal decisions precede header/row output writes; extent arithmetic
after bounded counts fits u64 and all successful row writes are within
56+24*r. Source is read-only and workspace unused. This establishes a
source-level ordered-map/serial induction under the stated invariant,
not a mechanically verified compiled machine-code theorem. It does not
assert generic Python Builder equivalence outside the bounded closed
author frame: Python Builder itself has no numeric/type checks. Actual
historical compiler-produced image differential and independent original
Core verification are separate evidence. No admission or generated
program execution is conferred.
