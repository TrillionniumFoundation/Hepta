# Independent review of the three selected SSE2 authors

This is a source review of exactly the three current Git blobs in
`PURE-REVIEW.json`, against their exact `2a03549ad6e9a6bf616a182b3888d10bdb2e134b`
counterparts. It is not a product qualification, package admission, native proof
result or performance result. No author entry point, HIA parser, VM, compiler,
native executable or model was invoked.

## Finding

No new blocking source issue was found within these three immutable files.
Their downstream machine-query projection, report reader, assembly linkage and
CLI are outside this review and were still being authored. A complete supplied
proof needs those exact selected-profile implementations and the original
qualification controls; the present result does not stand in for them.

The independent stdlib-only script executes just the extracted pure `schedule`
and role-successor functions. It verifies the following relationships:

* All three original four-vector SSE2 grammar tables are identical to both the
  new default and new explicit `unroll=4` tables, row by row and byte by byte.
* The original nine ISA/shape role sequences are unchanged.
* The single-vector sum and zero sequences are
  `1,2,3,5,6,31,32,43,47,52`; copy is
  `1,2,3,5,6,31,32,43,52,53`.
* The omitted role 4 is the absent four-vector interval step; role 42 is the
  absent bulk data block. Only zero also omits role 44, the absent merge of
  four accumulators. The single-vector grammar retains one 16-byte load step,
  the byte-tail step, the abort call and `ud2`.
* Exact type/domain rejection for the Python schedule includes booleans,
  floats and unsupported shapes or unroll values.
* The original object ELF layout and raw shared checker policy are unchanged.
  The final linked-text binding, input and text hashes, relocation checks,
  linked-byte interval extraction, caller/stack/tail obligations, and solver
  expected-verdict logic retain their original complete function ASTs.

The explicit object wire requires `HIASIMC2`, complete `n+48` input, ISA 1,
unroll 1 or 4, and byte tail 1. The proof coordinator requires exactly profiles
65793 or 66561. The checker selector retains the exact upper-word unroll check;
the actual complete text, each branch destination and the abort relocation
still pass through the selected grammar. The request is not accepted merely
from a selected-profile label.

## Fresh arena boundary

The retained `tools/hia_supplied_safe_core_proof_syscalls.S` blob
`377c8019cca2a027b109721946aba1e39cf8485d` was read completely (8248 bytes).
Its normal entry creates fresh anonymous private read/write memory, reads one
complete stdin request, freezes that input, and reuses its private arena only
across phases of that same request. There is no next-request loop. Consequently
the selected-mode scratch field does not create a demonstrated stale-request
bug in this retained normal entry. This observation does not authorize an
unreviewed multi-request caller.

## Required remaining integration

The new `HIASMOC2` reader and data-projection program must bind the whole
selected profile and actual binder bytes to the one-vector machine locations.
The R3/R4 report reader must validate the selected unroll, the exact role set
and all original input/final-text identities. Normal authoring, native
compilation, linkage, supplied proof execution, and the original negative
controls remain necessary. No claim is made about their outcome here.

The full pure report is 8475 bytes with SHA256
`9fdc6e269374edfc7607f1e157106e745b696e5a7e98bf2100ebcdc6b9c1ce4d`.
All six source inputs were read again and remained identical at the end.
