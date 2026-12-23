# Explicit AArch64 layout plans

The existing aarch64-direct Core API accepts the finite
hepta.hia.agent.aarch64-layout.v1 plan. This changes machine layout after full
Core admission. It adds no HIA syntax and consumes the same primitive Core
obtained from existing assembly, including hia-asm.v2, normalization.

The implementation is the existing hosted Linux AArch64 object emitter. A
selected native HIA component can own plan admission; this does not make the
whole AArch64 backend self-hosted. Existing macOS/Android scalar profiles and
the Agent MCP x86 plan contracts retain their original acceptance boundaries.

## Closed plan

All seven fields are required; additional fields are refused.

| Field | Meaning |
| --- | --- |
| schema | hepta.hia.agent.aarch64-layout.v1 |
| core_sha256 | Exact canonical Core digest, reverified again by the emitter |
| target | Exactly aarch64-unknown-linux-gnu |
| abi | Actual scalar or explicit borrowed-byte profile below |
| block_order | Optional per-function exact permutations; omitted functions retain Core order |
| function_order | Exact permutation of every original Core function |
| function_alignment | Exactly integer 4, 16, 32 or 64 |

The scalar ABI tag is hepta.hia.aapcs64.scalar.v1. If normalized
foreign_buffer_exports is nonempty, the required tag is
hepta.hia.aapcs64.borrowed-bytes.v1. These names describe existing AAPCS64 public
wrappers and the internal argument/result-array convention; they do not
introduce a different calling convention. The exact foreign export list and
extent limits remain bound by the machine image and publication re-emission.

An example using an already admitted assembly source is:

~~~python
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_aarch64_machine_plan import SCHEMA, TARGET, SCALAR_ABI
from hepta.hia_core_api import build_core

program = assemble_program(source_bytes)
functions = program.as_dict()["functions"]
plan = {
    "schema": SCHEMA,
    "core_sha256": program.sha256,
    "target": TARGET,
    "abi": SCALAR_ABI,
    "block_order": {},
    "function_order": [fn["name"] for fn in reversed(functions)],
    "function_alignment": 32,
}
receipt = build_core(
    program, "new-program.o", backend="aarch64-direct", machine_plan=plan
)
~~~

build_profiles()["aarch64-direct"]["machine_plan"] describes this actual API
surface. The standard language registry and its capability_layers.machine_plans
projection also publish it under machine_plans.target_profiles, bound to the
AArch64 target and aarch64-direct build profile. The legacy target/schemas fields
retain their original x86 meaning. An issued MCP service's selected
machine_plan_schemas and machine_plan_target remain the authority for that
service. This plan is not accepted as a v1/v2/v3/v4 x86 plan, and an x86 plan is
not accepted by the AArch64 emitter. Register assignments, instruction choices,
raw bytes, new targets, unsupported native helpers and arbitrary fields are
refused.

## Actual emission and custody

The emitter consumes the detached snapshot that passed admission. It never
looks up layout choices from the caller's mutable plan afterward. Canonical
function indices and private symbol names remain tied to the original Core
order. Explicit branches retain the entry, terminator and trap transfers;
CALL26 relocations retain their target symbols.

Function alignment inserts A64 NOP words only between function ranges. The ELF
writer receives max(16, function_alignment) as the .text section alignment, so
alignment is not merely an offset within an inadequately aligned section.
No argument register, callee-saved register, stack-frame rule or arithmetic
operation is selected by this plan. machine_plan=None retains the original
object and text bytes. An explicit canonical order with alignment 4 also emits
those same bytes but records a separate canonical plan digest.

Publication independently re-emits from supplied Core and plan and compares the
complete machine image. A different plan, Core, target or ABI cannot publish an
earlier image. Source bytes are read before and after emission and at the
publication boundary. With a selected HIA plan owner, its captured source/image
identity contributes to the backend custody digest and is checked again.
There is no new cross-request admission cache or metadata-only source check.

## Native HIA plan owner

The existing examples/hia_bootstrap/machine_plan.hepta owner has a separate
AArch64 session mode. HIA checks schema, exact field set, Core digest, target,
ABI, every permutation and alignment. The host captures bounded plain JSON,
transports exact observations and consumes the admitted snapshot; it does not
send precomputed policy answers to HIA.

The existing HEPTA_HIA_MACHINE_PLAN_MANIFEST selection is accepted by this
emitter only when a plan is supplied. The matching-source cold builder remains
tools/build_hia_machine_plan.py. The owner image itself currently executes on
Linux x86-64 LP64; its admitted output can guide cross-emission of AArch64
objects. All other native helper selections remain rejected by this route.
A stale, unavailable or refusing selected owner does not fall back to Python.

Original x86 modes, register lifetime policy and reference oracles remain
unchanged. New native controls disable the Python AArch64 policy and exercise
real owner admission, target/ABI/Core refusals, cross-schema refusals, caller
mutation after capture and selection disappearance before publication.

## Evidence and limits

tests.test_hia_aarch64_machine_plan.AArch64LayoutSourceTests observes original
object bytes, independent ELF symbol/section data, NOP gaps, branch destinations,
closed bindings and input rejection. Its explicitly named Core VM test executes
HIA policy code but does not claim a native mapping.

AArch64LayoutNativeTests requires the original explicit matching-source cold
receipt or explicitly labelled development fixture, following the existing
machine-plan owner test contract. A development fixture is not a cold
qualification.

tools/qualify_hia_aarch64_machine_plans.py retains all six original finite
scalar/resource/borrowed scenarios. Each runs canonically and under reversed
function/block orders at 4/16/32/64 alignment. Independent C callers check actual
entry addresses through volatile observations, all original results and
resource counters. The producer child forbids LLVM, the x86 emitter and
external process creation. Clang compiles only the test caller. Original tool
and target limits remain 45 and 30 seconds.

The qualifier accepts an explicit native plan manifest and its SHA256. In that
mode every planned emission disables the Python policy and records actual
admitted native owner identities. Canonical no-plan emissions retain their
separate reference scope. --execution qemu records emulation; --execution native
refuses unless the host is actual Linux AArch64. Neither mode qualifies a
macOS/Android profile or an installed Runtime MCP flow.

These are finite functional evidence and conditional structural preservation
checks, not whole-language safety or complete Core-to-ISA refinement. Alignment
can increase code size and may improve or worsen timing; the backend performs
no profitability search and this feature claims no speedup.

Primary ABI/instruction references:

- [Arm AAPCS64](https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst)
- [Arm A64 NOP](https://support.arm.com/documentation/ddi0602/2025-03/Base-Instructions/NOP--No-operation-)
