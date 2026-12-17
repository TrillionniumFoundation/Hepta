# HIA: current implementation and acceptance

## Integrated source and remaining migration — 2026-12-17

The current integration joins the complete module-compiler development with the
v9 language and twelve-tool Runtime adapter. The repository contains a working
direct machine-code language and bounded HIA selfhosting. Whole-product HIA
ownership remains an active migration.

| Layer | Implemented and observed | Remaining acceptance |
| --- | --- | --- |
| Core and direct backends | Typed assembly/Core, explicit effects and resource rules, direct x86-64 ELF emission, and separately declared ARM64 object profiles | Complete target-specific calling, resource, OS and device semantics |
| Native compiler | Original 126-function compiler self-generations and modified-source fixed points; complete four-module v5 compiler and regeneration of four backend owners | Each backend owner's own modular reproduction and current-source ordinary cold/installation closure |
| Explicit module workspace | Caller-supplied modules, HIA graph/frontend/object/linker chain, complete Core admission, and exact native-output publication bindings | Ordinary MCP workspace ingress, automatic partitioning and retirement of host admission/custody duties |
| Agent service | Current source catalog has twelve tools including coherent slot status; selected native journal, ledger, helper and byte-proof paths | Complete HIA request service, durable storage, transport and deployment ownership |
| Runtime | Current Rust adapter, native helper contracts, exact Hepta pairing, launch-unknown preservation and dynamic descriptor preparation | Replacement of remaining Rust/Python owners and current installation/restart/upgrade qualification |

### Integrated histories

Hepta main `dc7c2d68440cc030426054e19665b6f20a85290a` preserves both the
`8e31166` main history and `ac535570` module/install/worker/workspace history.
Its tree is identical to `ac535570`'s `4d61e95c141b8bfe27dc668a64954e0be8e26a41`.
The latter's [Core source/native run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50136235766)
and [formal/final-byte run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50136235751)
completed successfully. Their original source identities and environments remain
part of those results.

Runtime main `2df89bbe46897e5de35e67a1c95d46047f260afc` merges
[#476](https://github.com/TrillionniumFoundation/hepta-runtime/pull/476), retaining
current main research and the v9/twelve-tool adapter. The exact `07dcd4f3` head
passed [complete Runtime CI](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/50129375681),
[Audited](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/50129375830),
[Common](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/50129375677),
[helper-contract](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/50129375644)
and [hygiene](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/50129375622)
workflows before integration. This is source integration; installed services have
their own retained versions.

### Compiler capacity and actual module behavior

The classic monolithic compiler has **126 functions, 1,515 blocks and 8,141
operations**, under per-image limits of 128 / 1,536 / 8,192. The keyword variant
has 126 / 1,504 / 7,699. Those are per-image limits.

The [complete v5 compiler](../experiments/hia_compiler_modules_v5/README.md)
retains all 126 original function bodies across four modules and reproduces the
graph, frontend, object producer and linker. The
[scale experiment](../experiments/hia_compiler_modules_v5/SCALE_140.md) separately
executes a program with 140 reachable functions and 10,296 operations.
These completed observations supersede the older ten-function v4 closure as the
largest demonstrated module scope.

The [explicit workspace](../experiments/hia_compiler_modules_v5_workspace/README.md)
accepts user-supplied module boundaries. Its new
[publication observations](../experiments/hia_compiler_modules_v5_workspace/OBSERVATIONS.md)
record five owned attempts at `a09fdd3944f9049208c34a5dbe02e8f1eeae8a42`:
a four-function workspace and a 140-function/10,296-operation workspace compile;
missing SSA, private imports and exclusive-resource aliasing reject. The batch
contains 23 actual HIA owner calls and zero target execution. Each attempt keeps
the original 20-second owner, 10-second CPU and 3-second cleanup bounds.

Every retained graph result, frontend packet, object and linked payload is now
compared with its original guarded native output. The parent reconstructs the
actual graph/Core binding and checks each next-stage input. Fourteen protocol
controls and eight publication controls accompany the real runs. The prior
consistent-hash target-byte substitution is retained as a failing old-check
counterexample. Compile-only acceptance and executed-target acceptance remain
distinct states.

### Cold startup and source identity

Cold acceptance remains **180 seconds plus 3 seconds cleanup**, with a fresh
source export, no inherited compiler images, complete B/M generation chains,
independent references and every declared qualification phase. The current
loader preflight checks actual memfd sealing and procfd readback before costly
reference or seed work; it maps and executes no candidate code.

The `6bff9280` source tree passed 16 targeted host/contract controls and the
Core-only inventory. Its local CPython 3.12.16 cold attempt failed at 180.245
seconds while other compilation work was active. Ten of 38 phases completed;
cleanup completed in 58.7 ms with ECHILD and no remaining direct children.
That failed observation is retained as
`HIA_Cold_Preflight_Failure_20261217.zip` (SHA-256
`d91e7186ae26e7029711a07a6a76fa53dc97592d9cb614e03b60d98029cee980`).
The archive declares its report/log/image subset. Later source trees and host
conditions require their own outcomes; no timeout is accepted as a late pass.

### Ownership that still prevents old-stack removal

Ordinary `native` emission is a Python-hosted direct encoder. Explicit
`selfhost` and selected native helpers execute HIA implementations in their
published domains. Python generators, source admission/custody, process control,
SQLite-backed state and Runtime transport still own material product behavior.

Runtime's frozen compact native route registered 39 of its original 136 declared
handlers, while the current Rust public tool surface has 137. The frozen native
public HIA service remains an eleven-tool service; its existing ordinal 12 is
resource reading. Adding a twelfth frontend route requires a coordinated service,
SDK, schema, catalog and actual slot-observation owner upgrade. Source
registration alone cannot activate that replacement.

The common Mac/Android scalar fixtures, direct ARM objects and finite native
checks retain their specific target domains. Complete ARM compiler selfhosting,
mobile application lifecycle, Windows and GPU/NPU execution are separate work.

## Completion gates

1. Rebuild each module backend owner from its own module graph, exercise its
   behavior and produce the subsequent fixed point from current sources.
2. Rebuild explicit-workspace owners from an admitted current cold compiler and
   qualify the ordinary installed/API/MCP ingress with the same catalog bytes.
3. Complete HIA ownership of Runtime request/state/transport paths, then run
   native slot leases, adoption, rollback and restart recovery end to end.
4. Validate clean installation, upgrade and rollback on every declared device
   profile before removing the replaced owner.
5. Preserve every unique branch change in the selected main history, test the
   integrated behavior, and delete only branches whose exact heads are accounted
   for. Keep concurrent updates protected by explicit expected-head checks.

The contract, source identities and qualifications below are the technical
reference points. Historical CURRENT snapshots remain available in Git history;
this file presents one current state rather than appending competing snapshots.

## Technical references

- [Language and assembly](HIA_AGENT_ASSEMBLY.md)
- [Selfhost support and source inventory](HIA_SELFHOST_CORE_SUPPORT.json)
- [Selfhost program construction](HIA_PROGRAM_SELFHOST_BUILD.md)
- [Agent tool catalog](HIA_AGENT_NATIVE_TOOL_CATALOG.json)
- [Agent runtime contract](HIA_AGENT_NATIVE_RUNTIME_CONTRACT.md)
- [Explicit scalar-call machine-byte checks](HIA_SAFE_CORE_SCALAR_CALLS_V1.md)
- [Formal models](../formal/README.md)
