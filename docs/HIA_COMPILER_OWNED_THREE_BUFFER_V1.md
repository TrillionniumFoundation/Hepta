# Compiler-owned three-buffer policy v1

This is an independent, explicitly selected **source candidate** for the exact
original HIA compiler entry f0. No target execution or bootstrap success is
claimed. It leaves the registered resource-v2 profile, its 2 MiB owned limit and
its existing qualification method unchanged.

## Separate code evidence and memory ownership

The profile is `hia.compiler-owned-rww.v1-linux-x86_64`; its explicit authority
is `owned-compiler-rww-3mib.v1`. The public entry is
`hepta.hia_compiler_owned_modules.build_compiler_workspace`. It accepts the
existing four exact graph/object/linker/frontend manifest selections, constructs
only `compiler_resource_workspace(entry='f0')`, and calls the unchanged v2
public builder. There is no arbitrary workspace, alternate function, owner
callback, address, file descriptor or caller-created slot vector argument.

The retained `build.json` stays byte-for-byte the old **UNEXECUTED** v2 code
receipt, including its old memory-intent token. A separate
`compiler-owned-policy.json` binds its full SHA256, the original compiler
provenance, complete code ABI and source-manifest digest to the new host policy.
Neither record grants a valid pointer or proves a target run. The actual
HIARSC02/HRK2/HIARABI2 bytes, 256-byte descriptor, 16-byte slots and two-pointer
wrapper convention do not change: RAX/EAX carries status; the logical u32 is
read from the caller-owned u64 result slot and its upper half must be zero.

The new adapter independently checks this policy, the complete retained v2
objects/image/descriptor and the actual original compiler source. It reconstructs
the exact 125-function workspace before any region or target-image allocation.
This retains f110's internal bool, original u32 f0 return, five fill_range sites,
ordered effects and exact f45 direct-self-tail behavior without changing code
generation. An unrelated R/W/W function is not eligible.

## Fixed ordered regions

| Slot | Role | Type and authority | Maximum payload |
|---|---|---|---:|
| 0 | compiler_input | readbuf, owned-readonly.v1 | 1,048,576 B |
| 1 | compiler_output | mutbuf, owned-exclusive-mutbuf.v1 | 1,048,576 B |
| 2 | compiler_workspace | mutbuf, owned-exclusive-mutbuf.v1 | 1,048,576 B |

The independent aggregate is **3,145,728 payload bytes**. Each buffer remains
bounded separately. Exactly three buffers imply the aggregate maximum; the
explicit total check also records the policy and fails closed if it is changed.
A one-byte aggregate excess necessarily also exceeds at least one per-region
bound. The original v2 total remains 2,097,152 bytes.

Full original input plus 1 MiB output plus 1 MiB workspace totals **2,563,379 B**.
This arithmetic only establishes admission under the new memory policy.
Historical output length 673,413 B is not a current output oracle. Fresh
compilation must still fit the unchanged target deadline and image/producer
capacities, and match the complete output from the same source-bound fresh B3.
A small input result and full self-compilation are separate cases.

Every backing file is created exclusively in the task-owned directory. Input is
mprotected read-only. Output and workspace are distinct shared mappings so the
original parent can inspect exact bytes and canaries after confirmed cleanup,
including a prefix written before a later trap. No store sequence is atomic.
The aggregate excludes mapping/canary, image, slots, result and process-RSS
overhead; it is not a process RAM limit or a native sandbox.

## Unchanged execution boundary

The new request/result/region schemas are distinct from v2. Arguments include
closed role/type/authority fields and fixed basename-only storage conventions.
Readonly, unknown, swapped, duplicated, pointer-bearing or old-profile requests
are refused before region allocation/image loading. The source and all received
code/policy/argument files are re-read after a normal call. A trap still requires
the parent's original ECHILD/cleanup proof before it examines shared storage.

The original 2-second target owner remains mandatory. Existing compile-child
20-second and owner 180+3-second limits are not changed by this source candidate.
Reconstructing the original workspace is part of the adapter preflight; its
actual cost has not been measured for this profile and must fit the retained
owner boundary. No timing result is predicted and no budget is expanded.

Wrapper status zero, process exit zero or zero upper result bits alone cannot
establish compilation success. INVALID, NO_SPACE, timeout and an output mismatch
remain distinct non-success outcomes. The new result explicitly does not claim
target compilation or bootstrap qualification; a future independent parent must
join exact expected length/full bytes, untouched suffix, input/canaries, source,
selected-owner and cleanup evidence.

## Current source-only scope

The candidate adds five source paths, one contract-source registration and one
Source-only selector in the existing HIA workflow. The old v2 sources and the
existing 96c2 qualification method are unchanged. The nine pure Source controls
exercise policy admission, closed evidence binding and static placement before
target loading; they execute no HIA/native image. No new Native job, CLI, MCP
default or installed producer selection is enabled.

The existing setuptools `hepta` package includes the two new Python modules.
The compiler-owned public build remains a source-tree API that requires the
complete `tools` and `current_sources` closure. Its adapter, test and guide are
not new installed Agent resources. The existing installed worker hashes its
explicit resource inventory and Python package; it does not require every
source/cold/release authority file to be installed.

Support and coverage reports are regenerated from the exact candidate with the
existing official text generators. Their declarations do not prove execution.
An exact product source, fresh cold, four selected owners and independent
qualification must still be established for this policy. Prior v2, Source or
Native results are not transferred.
