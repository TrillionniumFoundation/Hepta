# Explicit module-built classic compiler installation

This experiment puts the complete four-module, 126-function compiler into the
existing object-only Agent producer path. It adds an explicit operator context
API and a pinned development installation. It does not select a new default,
change the existing producer schemas, add a Runtime worker flag, or qualify
shared/native execution through MCP.

The observed source base is `c19235d16f36b8b55bdf568b0d8e037746053bdf`
(tree `6b2e4f5a2f5e1add0ee79548d461e75231032945`). This branch is separate
from the frozen `e44063a7` / `8324f4ee` exact-pair qualification.

## The interface that is now connected

The archived v5 full compiler has three logical slots:
`(readbuf, mutbuf, mutbuf) -> u32`. Its C status channel is a separate full
64-bit zero return. The ordinary selfhost CLI calls six SysV arguments:
source pointer/length, output pointer/length, workspace pointer/length.

The new HIA packer writes a 99-byte bridge and copies the exact linked image.
The bridge saves all six incoming registers before constructing either slot
pointer. It reserves 72 stack bytes, aligns the nested call, initializes all
eight result bytes to `0xa5`, requires the complete C-status RAX to be zero,
and requires the result's high 32 bits to be zero. A protocol violation traps.
Only caller-saved registers are used.

The module-built original `f0` compiles the bridge packer, original Core-JSON
frontend, and original CLI packer. These HIA packers perform the actual image
copies and relative-call fixups. Python authors fixed instruction literals,
checks their exact result and controls publication; it does not replace these
native packing calls.

| Bound region | Observed value |
| --- | --- |
| Original module image | 679,936 bytes |
| Original public slot entry | offset 676,804; object 3, symbol 3 |
| Original wrapper | `554889e5e8732efdff31c0c9c3` |
| Bridge prefix | 99 bytes; call displacement at offset 58 |
| Adapted entry target | offset 676,903 |
| Adapted classic compiler | 680,035 bytes |
| Original Core-JSON frontend | 225,392 bytes |
| Syscall CLI prefix | 613 bytes |
| Final syscall executable | 906,040 bytes |

The CLI's one private anonymous mapping supplies three disjoint views.
The adapter does not grant pointer ownership to arbitrary external callers.

## Explicit operator use

```python
from experiments.hia_compiler_modules_v5_install.selection import module_compiler_scope
from hepta.hia_agent_service import HIAAgentService

with module_compiler_scope(module_manifest, expected_sha256):
    service = HIAAgentService(private_state_root)
    try:
        # Existing tools discover the selected producer and emit object files.
        # Use explicit primitive Core v8 and actual issued profile references.
        response = service.call(tool_name, arguments)
    finally:
        service.close()
```

This is an operator API. A tool request cannot provide an executable, manifest
path or replacement installation. The selection resets when the context exits.
Nested selections are refused. The unchanged public producer still refuses
shared output, explicit machine plans, foreign entries and implicit schema
upgrades for this profile. Generated object files confer no execution authority.

`ModuleSelection` checks its separate exact manifest/provenance schema,
the retained four objects and linked image, the true entry descriptor, the
new bridge/frontend/CLI layout, the native build observation and owned cleanup,
and 55 explicitly listed source inputs. The old selector's four-source contract
is unchanged. Historical module evidence retains its exact 45 source entries;
the two old support-inventory files are evidence copies and are never imported.
The reviewed inventory-only difference is checked explicitly. An unrelated
future source change is not automatically admitted.

Returned descriptions and receipts contain detached identities. The selector
also retains a canonical internal metadata preimage. New identity comparison
uses typed canonical JSON, so `False` cannot be substituted with `0`, nor
`126` with `126.0`.

## Actual local R3 observations

The complete raw archive, including source inputs, owners, guarded output and
workspace files, Agent state, receipts and C/assembly observers, is
[Hepta_Module_Built_Compiler_Installation_Agent_ABI_R3_20261217.zip](https://chatgpt.com/library?file_id=libfile_fde3_f-c3ae966c5be0819193f85cbd9d3927c2_8da960a3c0b48191a74898256d846263&account_id=personal).
It has 271 members, 4,146,429 bytes and SHA-256
`0e6b74e54d59f809fa548092654231c73766d83e59b6bf70ecce18e5539e650c`.
The machine-readable identity and scope are in `installation_evidence.json`.

| Observation | Result and exact counting unit |
| --- | --- |
| Native installation build | 16 native image invocations; paired full output/workspace checks; completed original owner and ECHILD |
| Ordinary Agent emit and encoding replay | 2 native compiler processes through the unchanged sealed-memfd path |
| Ordinary API and identity controls | 22 checks and 20 refusal controls passed |
| Same-key replay and service restart | Same response and retained producer; no additional compilation |
| Generated object ABI observer | 258 actual calls match the u32 arithmetic oracle |
| Actual bridge ABI fixtures | 5 independent machine-stub invocations |
| Actual HIA bridge-packer rejection controls | 2 invocations preserve complete output and workspace preimages |

During ordinary emit and encoding replay, the Python machine emitter and Python
object emitter were replaced by functions that raise on use. Neither was used.
The actual returned native build receipt was mutated; altered nested identity,
source hash, Boolean type and numeric type were rejected. Internal metadata
mutation, wrong pins, wrong entry/layout, incomplete historical identity,
contradictory cleanup, Boolean returncode and floating-point budget were also
rejected. Source pins and the default producer identity remained unchanged.

The positive ABI fixture checks all six arguments in their original order,
nested stack alignment, RBX/RBP/R12–R15 preservation, full return and entire
source/output/workspace buffers. The four negative stubs return low nonzero
C status, high-only nonzero C status, write only the low result word, or return
a nonzero high result word. Each actually produced SIGILL, with completed
bounded ownership and cleanup. These assembly stubs are test fixtures, not
HIA-generated code and not a machine-semantics proof.

The final CLI SHA-256 is
`d6c3e2d30d45c816d8e062ceefe0f54d9d380b489614a0c0cfed1509435d7a1e`.
The operator manifest SHA-256 is
`8225baf61a5d5400fbf30cdb6e87355cb42b21bc5bb233b8d3cb879ba582c66a`.

## Reproduction

Use this exact source branch and a fresh private output directory. Obtain the
original retained owner-reproduction archive described in
`../hia_compiler_modules_v5/owner_reproduction_evidence.json`; its SHA-256
must be `d543527385a6eb7c66ef46402e6826d289157cebd528918933df6a2990337123`.
Prepare the two historical support files from commit
`0ff780faf809fc111aaa89a6531c34a2171e429a` under the names
`historical-support-contract.py` and `historical-support-contract.json`.

```sh
python -I -B experiments/hia_compiler_modules_v5_install/build_installation.py \
  --archive /private/source-evidence.zip \
  --historical /private/historical \
  --output /private/new-installation
python -I -B experiments/hia_compiler_modules_v5_install/run_qualification.py \
  --manifest /private/new-installation/installation/module-manifest.json \
  --manifest-sha256 ACTUAL_NEW_MANIFEST_SHA256 \
  --output /private/new-ordinary-qualification
python -I -B experiments/hia_compiler_modules_v5_install/run_bridge_controls.py \
  --manifest /private/new-installation/installation/module-manifest.json \
  --manifest-sha256 ACTUAL_NEW_MANIFEST_SHA256 \
  --output /private/new-bridge-controls
```

A new build has new process/custody observations and therefore a new manifest
identity. Do not reuse the recorded R3 manifest pin for newly generated files.
The main native build and HIA-packer controls retain the 20-second wall,
10-second CPU, 256-MiB address-space and 3-second cleanup budgets.
The independent small ABI fixtures use 3-second wall and 1-second CPU limits.
No original compiler capacity or qualification deadline is enlarged.

## Qualification boundaries and retained failures

The installed compiler contains all original 126 functions, 1,515 blocks and
8,141 operations, with original function bodies. It retains the original
single-program input limits of 128 functions and 8,192 operations. It does not
dynamically partition arbitrary larger user programs. The earlier separate
140-function modular scale experiment remains a different interface.

The current result is a development object-producing path. Full cold
qualification, all-input compiler refinement, a whole-worker self-hosting
theorem and an installed Runtime MCP selection for this new module profile
remain outside this result. Python whole-Core admission, artifact/custody logic,
the host runtime, the operating system, caller assumptions and hardware remain
trusted. The explicit 55-source inventory binds the declared installation
inputs; it is not general attestation of every Python dependency loaded by the
host. The existing Agent installation separately binds its worker identity.

The initial remote selector exposed mutable nested identity objects. Its
returned-description alias was actually reproduced without native execution;
the corrected R3 actual build receipt now rejects the corresponding mutation.
An earlier remote actual-receipt attempt became `retired_unobserved`: past
execution is unknown and current quiescence was not established. Its request
must not be replayed. A later fixed remote R2 build was launched, but subsequent
read-only SSH queries failed; its terminal outcome also remains unknown.
Neither unknown is counted as success, failure or zero native calls. The R3
records come from a separate fresh local qualification. The remote R1 raw
files are not claimed to be included in the R3 archive.
