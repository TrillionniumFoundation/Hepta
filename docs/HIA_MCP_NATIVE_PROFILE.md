# MCP controllers within the fixed native Core profile

This change repairs three checked-in HIA controller sources that the unchanged
release compiler correctly refused. It does not raise compiler, source, image,
workspace, instruction, name, block, call-depth, or execution limits.

The retained parent is c7e19fe852ca57b78c77441d3ad2969ac198860e. That parent completed
all 60 native cold phases and the eight post-cold bootstrap constructions. Its
release build then returned 74 naturally after 585.228501919 seconds, within the
original 1,800-second native deadline. Installation and installed-source rebuilding
did not start. The earlier zero-phase refusal caused by an existing /tmp/.git is
also retained. Neither failure is reported as a completed release.

## Cause and changes

The release source builder returned 18 when the compiler rejected a controller.
The complete original controller recipe was inspected and its ten distinct source
batches were executed. Nine batches compiled after the two HTTP candidates were
substituted; the remaining batch identified the same problem in stdio dispatch.

| Source | Original boundary violation | Current structure |
| --- | --- | --- |
| mcp_service_dispatch.hepta | Total instructions exceeded 8,192 | 8,100 instructions; 73 functions; 762 blocks |
| mcp_http_dispatch.hepta | 10,051 total instructions exceeded 8,192 | 8,077 instructions; 73 functions; 762 blocks |
| mcp_http_events.hepta | Entry function had 2,120 distinct SSA names, exceeding 2,048 | Largest function has 1,968 names; 2,868 total instructions; 47 functions |

Dispatch now shares the operation that stores one scalar and returns the next
position. Every original text-bank selector, literal, write width, write order,
fallback, and return extent is retained. The author validates the original
word-store helper and each consecutive literal write before transforming it.
Its inverse restores the complete original AST exactly. The unchanged unsigned
addition and scalar store preserve wrapping and partial writes before a trap.

Events extracts the existing phase-100 body into one private helper. Its guard,
all other branches, and every original body statement are retained. The author
rejects preceding-local dependencies and verifies an exact AST inverse. The
metadata-stream changes are applied before this extraction, so the current
large-cache and large-event paths remain present.

The three generated HIA sources remain the runtime inputs. The Python changes
are development authors and observers, not runtime adapters.

## Executed qualification

All native candidate construction used the actual hia-source-build executable
retained from the failed release. Both original HTTP refusals were reproduced.
All three repaired full controller sources compiled twice with exact identical
images under the original 1 MiB source/image/workspace limits.

| Qualification | Actual result |
| --- | --- |
| Original retained 393 source controls, all original modules byte-identical | 393 passed, zero skips; original 900-second case budget retained |
| Original current-generation 10, Source8 custody 17, Linux runtime/terminal 47 | 74 passed, zero skips |
| Original HTTP canonical authorship | All 20 sources exact |
| Original HTTP metadata continuation assertions through original native seeds | All 59 passed |
| The same unchanged 59 case/assertion bodies through the release B3 compiler | All 59 passed |
| All stdio text banks, complete buffers, partial writes, traps, fallbacks, wrapping | 1,191 native original/candidate pairs passed |
| All HTTP text banks with the same complete comparison | 1,191 native original/candidate pairs passed |
| Extracted event phase, original native-seed image versus candidate B3 image | 44 cases passed, every complete 384 MiB state buffer byte-identical |

The 44 event cases include missing and redirected ownership, mismatched owner and
nonce, connection selection, all affected flag combinations, stream identifiers,
zero and 16 MiB ordinary payloads, large metadata sizes, original JSON errors,
missing-parameter behavior, malformed JSON, and cursor wrapping. Complete
post-state snapshots are retained as explicit zero-default buffers plus every
nonzero 64 KiB chunk, with a full-buffer SHA-256. Independent reconstruction
verified all 17,716,740,096 logical state bytes.

The first new bounds observer used RLIMIT_CORE=0, but the host's piped core
collector still delayed its deliberately faulting children. That diagnostic was
stopped explicitly and retained. The corrected observer disables dumpability in
only its own fault-test children; all original caps and case definitions remain
unchanged. Its 2,382 comparisons then passed. A separate event-observer syntax
failure occurred before execution and is also retained with its exact driver and
terminal output.

All 9,393 physical source files, including the two new development tools, were
hashed before and after the successful control run. Their bytes and modes stayed
unchanged. Frozen component sources, evaluation-window history, and the original
program runtime were not modified.

## Complete evidence

qualification/mcp-native-profile-20261128 contains the full evidence manifests,
chunk shards, capture and independent verification drivers, and source bindings.
The manifest covers 29,353 files and 6,031,359,872 logical bytes, including the
parent cold run, original failures, controller batch diagnosis, original tests,
new native controls, and all event state records.

Existing bytes already present in the retained parent commit are referenced by
that commit's exact Git blob identifiers and independently checked SHA-256 values.
Other bytes are in the included complete chunk archives. This avoids copying
4,386,127,003 already-retained source bytes into another set of Git blobs. All
9,114 referenced Git blobs and 1,850 new content chunks were independently read
and verified on a second host. No unverified hash-only replacement is used.

The manifest SHA-256 is
640391b1477893abd5617bc4110cc339595e6dd7334b369199fe0f2e8d9915d1.

## Scope

These results qualify this controller/profile repair and preserve the completed
parent cold run. A new complete cold, release, installation, and installed-source
rebuild must run using these changed native sources. Worker, public facade,
runtime replacement, all-branch consolidation, and legacy retirement remain
separate outstanding whole-system gates.
