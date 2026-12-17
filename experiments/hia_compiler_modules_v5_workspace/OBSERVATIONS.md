# Explicit workspace native-output binding — 2026-12-17

## Source and observation identity

The implementation and both pure control suites were observed at commit
`a09fdd3944f9049208c34a5dbe02e8f1eeae8a42`, tree
`4a04706e98707f3f4656422270ac2575509c51e0`, based on main
`dc7c2d68440cc030426054e19665b6f20a85290a`. Every final owned attempt used the
same exact source map:
`bc3cde9d1316a6635417349d2fcd13ca4246a7e6f9efae336dc051ef6bf77c38`.

The four selected HIA owner images came from the existing complete R2 archive
identified in `owner_selection.py`; its SHA-256 remains
`d543527385a6eb7c66ef46402e6826d289157cebd528918933df6a2990337123`.
There was no compiler-image substitution, capacity increase or target execution.

The complete retained observation is
`HIA_Workspace_Native_Binding_R2_20261217.zip`, 5,430,611 bytes, SHA-256
`65a2d762080324f35c913dcaabd12262b743bc00d193147ab0a353605b6a320f`.
It includes all five final owned runs, exact captured workspace/source maps,
original owner receipts, call requests and observations, complete guarded
mutable buffers, native objects and linked products, raw stdout/stderr,
pure-control logs, the preceding R1 observation and the regression replay.
These archived copies retain bytes and historical observations; extracting
copies cannot restore the original physical file or process custody.

## Final observations

All five original owners reported completion, successful cleanup, leader
reaping and ECHILD. The 20-second qualification deadline, CPU 10-second limit,
3-second cleanup budget, address-space/stack limits and original per-module
capacities were retained. Times below are observations, not new limits.

| Explicit input | Result | Completed HIA owner calls | Owned qualification | Entire command |
| --- | --- | ---: | ---: | ---: |
| 4 functions / 40 operations / 4 modules | `COMPILE_ONLY_PASS` | 10 | 0.658 s | 1.508 s |
| 140 functions / 10,296 operations / 4 modules | `COMPILE_ONLY_PASS` | 10 | 5.810 s | 10.428 s |
| Missing SSA result | `WORKSPACE_REJECTED`, `E_HIA_SSA`, whole Core | 1 | 0.654 s | 2.015 s |
| Private cross-module import | `WORKSPACE_REJECTED`, native graph status 4294967285 | 1 | 0.591 s | 2.113 s |
| Aliased exclusive call arguments | `WORKSPACE_REJECTED`, `E_HIA_LOAN`, whole Core | 1 | 0.771 s | 2.166 s |

The final batch completed 23 native calls: two complete graph/frontend/object/
linker chains plus three graph-only refusal paths. Each complete chain bound
all ten published products to its original native output bytes. No target was
loaded or executed. The input modules were deliberately supplied out of
dependency order; the actual native graph result selected the compilation order.

The large case contains 139 calls and uses caller-supplied boundaries of 35
original functions per module. Its total function and operation counts exceed
the monolithic 128/8,192 caps while every individual module retains the existing
bounds. It exercises this generic explicit workspace entry, rather than merely
reusing the prior fixed scale experiment's reported result.

| Product | Bytes | SHA-256 |
| --- | ---: | --- |
| Four-module linked payload | 4,352 | `ccab11a744969b609c70be4b34e4bd2530f9d1382597ee02af062d9e7699a44d` |
| Four-module image | 4,096 | `b63839f82c2796ecabb75df2c49536dd0f73a1e6b0ac3741f58a29afa795202c` |
| Large linked payload | 233,728 | `0b1776a5d840820a1969c8007addea913633ed10432379daa84f6e5c781649a7` |
| Large image | 233,472 | `f7cb27d5634e6501a73d4985a35b703207c67d776e8dce7fd8b8d346e6cd9537` |

## Concrete publication defect and regression

The previous parent reconciled each native output backing and separately
validated retained object/ELF products against child-provided hashes and ABI
structure. It did not compare each retained product with the corresponding
actual native output prefix.

A read-only final-admission replay used the completed R1 products. It changed
one byte at linked image offset 256 and updated the derived image, summary
hashes and ABI summary consistently. The original guarded outputs, completed
call observations and child report remained unchanged. The previous final
publication block from `dc7c2d68` accepted those supplied products as
`COMPILE_ONLY_PASS`; the new check refused them with
`retained product differs from actual native output bytes`. This replay made
zero additional native calls and did not map or execute the target. Original
product bytes were restored and rebound after the control. It is a reproduction
of the final-admission gap, not a claim that the entire original parent accepted
a modified on-disk child report in a fresh compile attempt.

The new parent reconstructs the admitted graph/whole-Core plan, checks the
one-to-one native call sequence, and compares every graph result, frontend
packet, object and linked payload directly with the original guarded output.
It also binds every next-stage source to the preceding product, checks object/
linker untouched tails, and retains original physical-identity and ABI checks.

Fourteen original protocol controls and eight new publication controls pass.
The eight new controls cover the consistent synthetic positive case, changed
target with matching hashes, changed object with matching hash, changed
frontend output with matching hash, changed graph output, changed linker input
with matching call summary, a reused native sequence and a changed unwritten
tail. Their synthetic objects and fake structural transport intentionally issue
no native compilation or ABI qualification.

## Remaining scope

These are explicit compile-only development observations. Whole Core admission,
framing, process ownership, source custody, installation and other host duties
still use their existing implementations. This work does not qualify ordinary
MCP workspace ingress, automatic partitioning, per-owner compiler self-modules,
full cold startup, all-input machine refinement or removal of the old host
stack. Those boundaries require their own current-source observations.
