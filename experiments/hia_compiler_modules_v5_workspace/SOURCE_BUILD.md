# Rebuilding workspace owners from source

The explicit source-build entry removes the R2 archive as a prerequisite for
new CI observations. It builds only the existing four HIA owner sources and
requires their exact existing image hashes and sizes. It does not select a
different compiler backend, broaden module capacities, execute emitted targets
or change ordinary compiler/MCP defaults.

## Qualification command

Run after a complete matching-source cold qualification in the same checkout:

```sh
python -I -B experiments/hia_compiler_modules_v5_workspace/run_qualification.py \
  --cold-report "$RUNNER_TEMP/hia-cold.json" \
  --output "$RUNNER_TEMP/hia-workspace-source-qualification"
```

The entry uses the existing strict cold admission gate. It binds the exact
completed outer report, nested report, current complete source manifest and B3
image. The original cold limits remain 180 seconds plus 3 seconds cleanup.
An incomplete cold report is rejected before a qualification directory is
created; it cannot switch to development mode.

The admitted B3 is a compiler input for a separate development build. A new
owned process compiles the current graph, frontend, object producer and linker
sources under a single wall-20/CPU-10/cleanup-3 budget. The parent waits for
successful original-owner cleanup and ECHILD, checks the actual guarded output
backings and exact fixed image prefixes, and publishes a source-build report.
The build itself does not load its produced owners or any target.

The qualification then makes five explicit workspace attempts, each retaining
the original wall-20/CPU-10/cleanup-3 budget: the four-module small input,
140 functions and 10,296 operations across four modules, missing SSA, private
import and duplicated mutable authority. Successful complete observations
contain four owner-build calls and 23 workspace-owner calls, with zero target
executions. A trap, timeout, unexpected refusal, incomplete cleanup, changed
input or image mismatch keeps the relevant report at HOLD.

CI should retain the entire output directory, including failure evidence.
The generated owners and their copied receipts remain development selections.
A successful strict compiler-input gate does not qualify the workspace path
as a complete cold bootstrap, ordinary MCP service or whole native stack.

## Separate development-only input

For local development with the separately known 627,843-byte flat compiler
whose SHA-256 is
515c38463d19e40c88f136b70386902d5dfc9b6cc7ca8ddd2f18bee7a702aa3a:

```sh
python -I -B experiments/hia_compiler_modules_v5_workspace/run_qualification.py \
  --development-compiler /absolute/private/B3.image.bin \
  --output /absolute/private/new-development-observation
```

This option has its own explicit compiler-input scope and admits no cold report.
It does not claim a cold qualification for the compiler or workspace. A local
B0-to-B3 development bootstrap, if needed to obtain those bytes, is counted and
retained separately from the four-owner and 23-call workspace observations.

## Reusing the just-built owners

A separate compile can select the exact source-build report:

```sh
python -I -B experiments/hia_compiler_modules_v5_workspace/compile_workspace.py \
  --workspace /absolute/private/workspace.json --entry begin \
  --owners-build /absolute/private/qualification/owners-build \
  --owners-build-sha256 EXACT_BUILD_REPORT_SHA256 \
  --output /absolute/private/new-compile-observation
```

Selection rechecks original mutable custody before copying a closed evidence
inventory. Child and parent validate the copied source/image/receipt binding
and preserve the fixed owner-image allowlist. Copies preserve bytes; they do
not restore the original process or physical-file identity. The existing exact
R2 archive route remains a distinct, unchanged selection.

## Source checkpoint status

The initial source-build checkpoint has no successful native observation yet.
The cloud executor disconnected before its validation process started. The
preceding observations in OBSERVATIONS.md describe the archive-selected path;
they do not count as execution of this new source-build entry.

Pure admission controls are available separately:

```sh
python -I -B experiments/hia_compiler_modules_v5_workspace/test_source_owner_admission.py
```
