# Controller installation tools from a cold compiler

The seven product changes apply to the product-only Git tree `93a366d2ed269bd3c05c26562017db8ae197d772`. The resulting tree is `b82b33a5e00d24bab551ff0264b85941ee7a8749`. This directory contains the separate experiment, independent comparator and redacted results.

## Selection and limits

The existing invocation of `tools/build_hia_controller_install_tools.py` keeps its B0 route. Explicit selection requires all of `--compiler`, `--cold-report`, `--source-builder-manifest` and `--source-builder-manifest-sha256`. The flat compiler must match the current complete cold replay. The source builder must be a pinned v3 build. Missing, partial or older selections fail before creating outputs. No installer, production switch or authority is granted.

The selected path emits an observer from the checked HIA source and compares its entire ELF to independent VM results before compiling components. A fresh sealed HIA observer executes each generation, component and packer. The two successive flat compilers and seven images keep the original 1 MiB capacity and workspace. The three packers use zero workspace. The HIA helper emits the actual tool frames. The host verifies every header, component, output byte, unused tail and adapter placement. Report publication comes last and preserves the 0500 executable modes.

## Reproduction

Use an executable private temporary directory on Linux x86-64. Set `SEED` to the reviewed native compiler with SHA256 `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`. Set `CHECK_PYTHON` to the existing offline test interpreter with the project's dependencies. Run `bash experiments/hia_native_controller_tools/run.sh` in the checkout. The script prints its work directory. It builds the current cold, original and selected paths, runs the full regression list and the installed component cases, and cross-checks the reports. The checked original file inventory came from a fresh build before any product edits. Absolute paths, raw logs and binary artifacts stay in the private work area.

The tested cold passed 11 of 11 checks in 83.923 seconds. Three comparisons agreed on all 12 files. The audited API call used 29 sealed processes, including 12 native ABI observations. It still used the host for admission, adapter author replay, observation protocol supervision, validation, JSON evidence and publication. We counted 20 adapter-authoring tool invocations, including the original resource-limited assembler. An initial audit stopped on that wrapper. The final audit checks the wrapped assembler and counts it explicitly. The historical tests still use their own independent Python loader for constructing the separate release-selection comparator.

The evidence covers 117 distinct tests and 11 selected replays with identical test IDs, 81 refusals and 104 standalone boundary cases. The 81 refusals include 20 pre-execution failures, changes to every sealed output, ABI source/status/tail faults, diagnostic retention and publication races. No complete nineteen-role installation or whole-toolchain-native claim is made here.
