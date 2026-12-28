# Local native qualification of f94386a

These observations refer to Hepta `f94386a753e5812a18f73afab68d749010ac271d`,
tree `a7768d39cef0dbec630f9234afd56763db4b0ad9`. The records keep
their original source pins when the reports are added to a later tree.

## Compiler, checked release and Worker

The [matching-source cold and encoder observation](encoder.json) records the
three equal compiler hashes, changed-source successor check, native encoder
entries and the identities of the selected Worker and backend. All 9 component
tests, 56 original callers and 8 checked-release cases passed. Retained encoder
entry was forbidden. The two additional cases each dispatched 23 fresh Worker
processes and observed three owned execution children. Each compared a program
with itself. Both evaluations returned `unchanged`. Lease recovery succeeded
and use after release returned `E_HIA_LEASE`.

## Agent and private release

The [Agent report](agent.json) and encoder observation share a cold-report hash.
The HIA framer rebuilt the Agent three times. All flat, ELF and exec profile
outputs matched the reference builds. The [private release experiment](../../../experiments/hia_agent_rebuild/README.md)
used that source with a separately pinned HIA release framer. Its native
installer and selector matched their cold-built references. The experiment
made no changes to a live service.

Run `python3 -IB check.py` to verify the projection consistency and helper
source identities. The check does not rerun the executables. The full original
process outputs and manifests remain private. The
[three-platform scalar checks](../hia-portable-scalar-f94386a/README.md)
have separate original captures. These local Worker observations exclude
Rust MCP and SSH.

## Installed wheel and distinct candidates

The [installed wheel](wheel.json) used the same encoder manifest and cold
report as the source observation. The two 23-process checks ran outside the
source tree, with 512 wheel members checked. Mismatched or absent pins and
a missing profile failed closed. The independent
[comparison of different programs](../../../experiments/hia_encoder_comparison/README.md)
includes both a smaller loaded library and a tie. It also retains divergent
controls that passed the original finite examples but failed the proof.

## M3, native Core and JSON

The [local chain](m3.json) reached LOCAL_M3_DEVELOPMENT_CHAIN_PASS on Linux
x86-64. The compiler cold replay took 69.10 seconds. The 19 generation
stages accounted for 175 native invocations before the three interrupted
and recovered installations. Both Core and JSON rejected 12 invalid
packages and accepted two controls each. The three local Worker runs
used 49, 51 and 73 processes. Each reproduced the same 629,272-byte
object from the complete 126-function compiler. These checks emitted the
compiler object and did not execute that emitted object.

Two earlier runs on a second Linux host against e8e4620 reached the JSON
Worker and timed out at process 38, once on disk and once on tmpfs. The
owner recorded a 45-second timeout and completed cleanup. The successful
f94386a observation on a different host does not explain the earlier
timeouts or establish a cross-host bound.

## Current MCP role compilation

The [two-entry comparison](roles.json) used the Agent’s flat assemble
entry and standalone compiler on all 62 unique sources for 64 roles.
Both use the same compiler implementation. For 58 sources representing
60 roles, the nonempty outputs matched byte for byte. Both entries
returned code 2 and no object for the other four sources.

The [modular compilation](modular.json) used the same source digests for
those four complete inputs. The modular and recursive/bool predecessors
admitted 124 and 160 native calls. The word64 compiler object reproduced
itself from its complete 344,485-byte source. All four remaining inputs
then compiled in four modules each, with ten native calls per source.
The resulting internal slot images have a different ABI from the first
58 images. Combining the two counts establishes source compilation
coverage only. These observations do not execute an assembled service.

A separate word-memory behavior run stopped at the first helper's object
admission. The original object compiler requires a broader effect
declaration than the fixture supplies. Testing the same operations with
broader declarations exposed additional comparison and control-flow
restrictions. No behavior pass is attributed to this revision.

## Replication, storage and transport

A [second Linux host](m3-second.json) independently completed the same
14 steps. Its cold replay took 69.98 seconds. Its three Worker observations
match the first host's complete object SHA-256 and size. The two chains have
different receipt identities. Earlier e8e4620 timeouts on a third system
remain separate observations.

The [component summary](components.json) includes the source-built v95
Store engine and the second host's cold-report hash. It passed all three
original direct Store tests with the retained root hash. The default SQLite
backend remains unchanged. Seven controller filters passed 26 tests with
681 native calls. The stateful build produced eight controller components
and the installer. Their component suite passed 58 tests. A separate job
entry test passed 16 positive and 50 refusal cases. The three installation
tools passed 55 release checks and 17 subprocess checks. The scopes overlap
and do not establish an installed, fully working controller.
See the [job entry replay](../../../experiments/hia_controller_components/README.md).

The [Rust MCP and OpenSSH observations](../hia-mcp-20261228/README.md)
are bound to the first chain. They use a separate private loopback daemon.
The five module profiles account for 585 MCP calls and 512 terminal jobs.
The complete object matches all six local runs. The separate scalar profile
covers actual execution. The module profiles refuse invocation by design.

## Complete native service assembly and private startup

The later [full build](package.json) used the same digest for each of
the 62 sources throughout. It rebuilt 64 roles through the modular and
classic paths, including the four inputs refused by the original flat
comparison. The source owners completed 620 native calls. The bridges
completed 1,550. The packers completed 4 bridge, 27 audit and 4 service
calls. A separate readmission repeated the original checks against the
retained files. The counts refer to one build. The readmission preserved
the initial assembly-only flags.

A [subsequent startup observation](discovery.json) ran the resulting
10,656,506-byte service from a fresh private directory against a verified
19-file controller. Missing arguments and incorrect configuration and
controller digests all exited 65 without a child or response. Each normal
process launched its embedded request audit over a file descriptor. An
initial trial expected one process and stopped at this second process.
The final trace requires exactly the service and its native audit launch
for each success, with zero connection attempts. This boundary excludes
SSH and Worker jobs.

The service negotiated MCP 2025-06-18 and returned all twelve HIA tool
declarations, including every field in the controller catalog, as well
as three local tools. Discovery returned 158,854 identical bytes on two
launches. Two further launches read the empty history, archive and usage
counters. Both returned the same 160,292 bytes. This verifies empty-store
startup and local reads. It leaves nonempty recovery and job delivery
separate. No active installation was changed.

Run `python3 -IB docs/evidence/hia-native-f94386a/check_package.py`
to check the archived data. The [replay procedure](../../../experiments/hia_mcp_native_rebuild/README.md)
describes the required private inputs.
