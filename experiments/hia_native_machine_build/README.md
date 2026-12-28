# Native build of machine control and execution observation

The paired source-builder options select the admitted v3 builder for
`build_hia_machine_state.py`, `build_hia_machine_instructions.py`,
`build_hia_machine_object.py` and `build_hia_execution_observation.py`.
Without the pair all four keep their existing command behavior.
The HIA program emits 23 distinct unit manifests and two complete ABI tables.
The host independently validates the compiler, input sources, ABI, images,
canonical wire bytes and command records before publishing the root manifest
last. The original leaf bound stays at 1024 bytes. The separate two-bundle
grammar admits at most 2048 bytes and verifies each nested row. The checked
machine-object table occupies 1060 bytes.

## Evidence

The baseline product tree was `c27fdaab05b9e50a818b93e674a3f990334a6097`.
Its original compiler and four original build tools produced the independent
`original.json` inventory. The changed product tree
`1725f145283a2415c1540e7ed1b345746c8277a0` passed source checks and
all 11 cold checks in 79.722 seconds with the original 180-second limit.
An initial shell invocation completed source checks and stopped before the
cold command because its subprocess lacked the work-directory variable.
The cold run then used the same private directory and two lightly loaded
logical CPUs on separate physical cores. The reproduction script keeps
the work variable in the same shell.

All 23 machine images and 25 manifests matched the baseline and both fresh
CLI paths. The selected API also reproduced the CLI build records. Process
observation checked the inputs, outputs, execution identity, original deadline
and write seals for 158 native invocations. Host compiler entry points and
host JSON rendering of standalone unit or bundle manifests raised errors
during selected builds. The host still handles source admission, command
scheduling, verification, diagnostics, outer build records and publication.
The default route, authorization, installed authorities and production settings
remain unchanged.

The 126 distinct tests comprise 82 regression tests and 44 original consumer
tests. The four consumer suites made seven fresh selected builds including
the dedicated encoder, with 182 observed HIA children. All four offline
wheel builds, installations and isolated installed executions exited zero.
The adapter passes the paired builder arguments only on the matching cold
fixture. Original tests for invalid inputs still take their original paths.

The 127 refusal exercises ran 2458 observed native children. Cases include
all unit sources, both ABIs, stale builders, damaged images and digest results,
swapped manifests, incorrect paths, deadline failure, diagnostic capture,
late evidence changes and competing publication. In each failed publication
the builder withdrew only its own links. In addition, 202 direct command
tests executed the actual sealed image, including changed digest positions,
truncation, excess input and the original standalone limit.

## Reproduction

Run `bash experiments/hia_native_machine_build/run.sh` at the project root
with the native filter observer included. Set `SEED` to the reviewed raw M3
compiler and `CHECK_PYTHON` to the offline packaging interpreter with solver,
setuptools, wheel and pip. Choose an executable temporary filesystem with
several GiB free. The scripts use fresh output directories, keep all detailed
command streams private and never activate a deployment. The timing, build
records and evidence hashes identify this particular run. The image and
runtime manifest pins are checked again on each reproduction.
