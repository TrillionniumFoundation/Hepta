# Current HIA build coordinator

The public build coordinator in `hepta.hia_program_native` enters the compiled
`examples/hia_bootstrap/native_build.hepta` image for these operations:

| Entry | Responsibility |
| --- | --- |
| `_implementation_hash` | Bind the current implementation and admitted native image |
| `validate_block_layout_plan` | Preserve plan admission and diagnostics |
| `emit_program_machine` | Select and retain the actual encoding dependencies |
| `_emit_program_machine_with_encoding` | Coordinate complete emission with the admitted encoding |
| `_inspect_object` | Inspect and validate the produced object |
| `_read_artifact` | Read a bounded ordinary artifact without following symlinks |
| `_run_logged` | Record real process launch, outcome, output and failure |
| `_host` | Observe the host ABI and machine properties |
| `compile_program_machine` | Coordinate object and shared-library construction, including verified linkage |
| `build_program_machine` | Coordinate verification, emission and publication |

The nine original public coordinator operations and the current inner emission
operation retain their signatures. Their former Python policy bodies are not a
runtime alternative. A missing selected or installed component raises
`NativeBuildUnavailable` before the policy runs.

The HIA image controls branches, foreign effect claims, exception paths and
retirement of owned references. The Python API supplies fixed object and OS
ports, including the existing verifier, selected lowering owners, linker and
publication interfaces. Those dependencies retain their own qualification
domains; this component does not grant them a whole-stack qualification.

## Construction and selection

Build the component from a completed current cold qualification:

```sh
python -B tools/build_hia_json_preflight.py \
  --candidate native-build \
  --compiler /absolute/path/to/current/B3.flat \
  --cold-report /absolute/path/to/current/qualification.json \
  --output /absolute/path/to/new/native-build-component
```

An explicit caller selects the resulting `manifest.json` through
`HEPTA_HIA_NATIVE_BUILD_MANIFEST`. The five-field manifest binds the complete
HIA source, actual image, compiler identity and adjacent image basename. The
builder retains the actual compile receipt and complete current source
qualification. A component constructed only for development has no cold or
installed-release authority.

An ordinary installed call can select the independent package-owned
`_data/native/default/full_cost/native-build-bundle.json`. Its hash is the last
entry of the complete 21-field native default data pin. The existing Core ELF
owner set retains its own inventory. An explicit Worker scope can consume the
new component only when that scope's pinned helper bundle includes
`HEPTA_HIA_NATIVE_BUILD_MANIFEST`; it cannot acquire an undeclared package owner.

The call scope captures the actual current Python source closure and native
build roles, observes selected executable mappings, retains its native owner
through nested calls, and checks complete source, manifest, image and mode
records again after callbacks. Normal returns and exceptions restore the
previous context. No cached closure, executable choice or successful receipt
can replace the terminal physical checks.

## Complete current qualification

```sh
python -B tools/qualify_hia_native_build_current.py \
  --manifest /absolute/path/to/current/native-build-component/manifest.json \
  --head FULL_FINAL_GIT_COMMIT \
  --compiler /absolute/path/to/current/B3.flat \
  --compile-receipt /absolute/path/to/current/native-build-component/native-build.receipt.json \
  --output /absolute/path/to/new/native-build-qualification
```

This executes all 114 original method identities against the current public
entry points, followed by seven mechanical unpack controls and fourteen
component admission controls. It records planned, started and stopped methods,
actual native preparation counts, failures, source and artifact identities,
and terminal readbacks. The observer uses interpreter events restricted to the
native preparation function. It does not replace public functions or the
native transport.

Six further controls exercise the final source-binding API in actual private
Git repositories using the real compiler, image and compile receipt. They
retain a successful public native call and reject wrong or changed commits,
dirty or late source bytes and modes, changed manifest/compiler/receipt/image
bytes, a replaced receipt reader and mutated binding metadata. They are an
additional domain; the 114 caller methods and existing 21 controls keep their
complete inventories.

For an outer full-repository observer,
`current_build_binding(manifest_path, expected_head=..., compiler=...,
compile_receipt=...)` is a context manager. All three artifact arguments are
physical paths. It does not hold an active native owner over the observer's
tests. Entry binds the real Git head and tree, clean tracked worktree, complete
Git blobs and physical modes, runtime native roles, all tracked package/tool
Python producers, the actual component mapping and the original strict
compile-receipt checks. Its yielded dictionary records `source_head`,
`source_tree`, `manifest_pin` and `source_files`; the
`source_bytes_modes_stable` field becomes true only after successful terminal
checks. It has no independent PASS or cold-release claim.

When the six binding controls are run through bare discovery, their actual
compiler and receipt paths are supplied through
`HEPTA_NATIVE_BUILD_CURRENT_COMPILER` and
`HEPTA_NATIVE_BUILD_CURRENT_COMPILE_RECEIPT`. These are QA input paths, not
additional production selectors. The complete qualifier sets and restores
these values itself.

The fixed caller fixture declares two preexisting current method updates:
the route-inventory method includes the explicit current object/native and
verified-machine flags, and the future-version refusal method uses version 10
because version 9 is now admitted. All original 114 method identities remain.
This current domain is distinct from a byte-identical replay of the historical
114 source files. Historical native-build 26-method evidence also retains its
original domain, including its historical unselected behavior.

Component qualification does not claim a complete cold release, installation,
default wheel or whole Worker/MCP qualification. Those gates consume the same
registered current source through the final release construction.
