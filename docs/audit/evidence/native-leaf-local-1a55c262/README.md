# Exact-source local qualification of the HIA native scalar leaf

The tested source is **1a55c26233c0585b39e415d06e4ab65b79831916**, tree **48d47a22f6e99455538726932aa704544dc7c9e5**, with 3,187 tracked files. This is a documentation-only evidence publication. It does not transfer qualification to the evidence commit or to a later combined source tree.

| Gate | Result | Time |
| --- | --- | --- |
| Fresh classic cold, original 180 s plus 3 s cleanup | 11 outer and 5,049 nested checks passed | 82.841 s outer |
| HIA native producer and raw frame | 16 tests passed, 0 skipped | 1.778 s unittest |
| Explicit leaf Agent service and lifecycle | 11 tests passed, 0 skipped | 72.016 s unittest |
| Existing B04/shared/program/installed-resource regressions | 46 tests passed, 0 skipped | 78.773 s unittest |
| Source-only controls before freezing | 11 tests passed | Overlaps later suites; not an additional independent total |

The four success logs and portable producer manifest are complete original bytes. They were recovered from the tool output already returned before a remote-host outage and checked against the originally recorded SHA256. **The other JSON files are metadata projections**, explicitly marked as such. In particular, this package does not contain the complete original cold report, its 33 MB of nested observations, the three original EDQUOT logs, the full 3,187-file source map or the producer binaries. Their original paths and available hashes remain recorded. Missing raw bytes were not fabricated, and no tests were rerun to recreate evidence.

## Original failures remain visible

The first producer, Agent and regression attempts stopped during native fixture setup with Errno 122, disk quota exceeded. They remain FAIL in [ORIGINAL_FAILURES.json](ORIGINAL_FAILURES.json). At those failures, only 1, 3 and 18 test methods respectively had run; the unstarted native cases are not counted as successful.

The original temporary directory was a tmpfs with a user quota. Later 1 MiB write/fsync probes succeeded on both that tmpfs and the task-owned ext4 filesystem, so a numerical user-quota threshold or stable reproduction was not established. New attempts used separate task-owned ext4 TMPDIR directories. No source, test case, selector, internal deadline, mount or quota changed. The passing cold was not repeated. No unrelated files were deleted.

The earlier c271 product and fixture failures are preserved in [the original CI directory](../native-leaf-c271329d-original-ci/). They cover the missing closed-schema checker method, distinct Core/raw-frame identifier bounds, source and installed-resource omissions, and an incorrect negative-test error expectation. The newer successful results do not relabel those failures.

## What this qualifies

The finite Linux x86-64 producer is HIA code that admits a bounded input frame, checks SSA references and explicit inclusive register lifetimes, emits native instructions and writes a one-symbol, zero-relocation ELF object. The host serializes and captures the original inputs and outputs. It does not silently select the retained Python emitter.

This first slice accepts one u8 argument/result, one straight-line block, at most 64 operations and an explicit v1 allocation using r8, r9 and rdx. The public Core name bound remains 128; the separate raw frame allows 192. The 129/193 negative controls are distinct. v2 instruction forms, memory, branches, calls, spills and general optimization are outside this producer.

The consumer tests independently validate the supplied final bytes with five finite SMT obligations, bind the complete executable RX region before and after execution, and observe the entire 64-bit RAX under four high-input patterns over the 256 u8 values. The separate Agent tests exercise actual evaluation, adoption, held/future leases, rollback and eight owner combinations, plus rejected proof, mismatched reports, lost-result fencing and the existing incomplete-cost refusal. These are local Python Agent-service tests; they are not an actual hepta-runtime MCP joint.

A separate persistent producer was built by the normal builder from the exact fresh cold after unittest had cleaned its temporary producer. Its selected worker/backend identity uses both explicit leaf profiles. It does not substitute a default-profile backend digest.

## Limits

This bundle claims neither complete official CI qualification nor an actual Runtime joint for this source. Those results are tracked separately. It also makes no claim of whole-language self-hosting, universal compiler/verifier/kernel/hardware safety, proven NDU economic gain or performance superiority over Rust/C++. The finite producer manifest binds eleven explicit source files; it is not a proof of all transitive Python implementation behavior.

Local Python was 3.14.4. It is not represented as the official CI's Python 3.14.10. A future combined tree must obtain its own matching source, cold and installation identity.
