# Short argument journal coalescing: selected candidate, native gate pending

This directory retains a narrower candidate after the broad small-record
candidate passed finite native correctness controls but regressed on the
8,192-record component workload. The broad candidate and its original negative
measurement are retained in `../component-v2/`. Its `../ordinary-author-v1/`
staging must not be promoted as a default on that result.

## Decision from the original native outputs

The broad candidate combined any nonempty body of at most 1,024 bytes with the
64-byte journal header. On the 8,192-record plan, driver elapsed time increased
from 499.040260 ms to 868.616954 ms, and unchanged native archiver elapsed time
increased from 386.835018 ms to 539.992448 ms. Physical bytes increased from
1,165,633 to 1,196,873 despite chunks falling from 20,480 to 12,288. These are
single finite observations, not statistical performance estimates.

Full original physical-journal attribution identifies different effects by
operation. Literal records grew from 343,090 to 521,018 bytes and lost 1,280
backreferences. Word records lost all 2,040 backreferences. Length and drop
records had no backreference loss and shrank from 347,145 to 274,447 and from
245,766 to 180,223 bytes respectively. Encoded-size SHA padding calculations are
a model of potential work, not an observed SHA call count or CPU measurement.

The selected candidate therefore combines a body only when the payload length
is zero and the argument body is 1..32 bytes. Literal payload framing and the
40-byte word argument body retain their original path. The source shape scan
of all 60 original plans found 236,782 eligible nodes among 479,890 nodes. That
scan executes no plan operations and does not establish actual cache hits or
whole-build savings.

## Complete source-only author result

The original complete policy author and normal document renderer from source
`aa91273099b1b7e4b358d7e4e19bb2b3263753d3` reproduced the checked-in original
375,043-byte HIA source exactly. All 11,239 tracked source files (704,286,500
bytes), their modes and physical observations were identical before and after.
The complete inverse restores the original 67,453-byte policy. Among all 73
functions, only `journal` changes. The source-only run took 13.370699729 seconds;
no emitted native program was executed.

The candidate HIA source is 376,461 bytes, Git blob
`c76d2d21e392ad024ddfd9fade4af4692414d048`, SHA-256
`cf190d253431fac254f92354d4f3389edd0a93bab93b2bf7d6105c86b7f9b40c`.
The helper is 3,693 bytes, Git blob
`94f5ccedb3f2280e727a699fbb5a3696cc33d5e2`.

The byte-model boundary check compares the original and transformed journal
functions for 5,676 cases: every admitted argument count, eleven payload
boundary lengths and four recorded result lengths. All logical prefixes match;
18 first-failure guard pairs preserve the original immediate failure behavior,
and five altered-source controls are rejected. This checks finite prefix
semantics, not machine-code correctness or full result-byte processing. The
selected scratch interval is [62064, 62096), strictly before SHA storage.

## Next acceptance gate

Run the same two finite native component plans with the new exact source pin,
the unchanged native archiver, full logical output and receipt comparisons,
the existing corruption controls and the original 180+3-second owner and
30-second per-construction limit. The expected chunk-count reduction must use
the new predicate while every plan operation and expected logical byte remains
unchanged. Preserve every input, native image, journal and owner observation.

Only an acceptable native result supports normal producer integration. Then
the changed driver needs a newly produced preseed with its actual sixteen
source pins, the original eleven-call preparation path and the normal native
contract producer. It does not authorize a hosted writer to overwrite a native
contract. Full current-source cold construction, installation rebuild and
release binding remain separate open gates.

The original policy/HIA bytes are already retained in `../v1/` and are not
duplicated here. This directory changes no production default or source file.
