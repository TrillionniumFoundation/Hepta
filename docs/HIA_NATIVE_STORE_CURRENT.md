# Current-source native Store build and direct runtime controls

This restores the independent Linux x86-64 Store engine from commit
`27549d17f7603646caacb91298291e1c3ff8c7e7`. Its 30 Store HIA source files,
required transaction and cost-sequence companions, syscall adapters and
original runtime cases retain their historical bytes. The default Agent
Store remains SQLite and the current v4 artifact binding remains unchanged.

## What is executable

`tools/build_hia_agent_store.py` retains the original build flow: 25 filtered
units, four complete modules, their manifest and the final Store executable.
The original build plan is byte pinned by SHA-256
`1c869c510ad64df0a0221a85365b942a7aaa01f71fe5aaeb80f60c82562b233d`.
The final original root pin remains
`133d2faea38dca23389eaaa3e1616c8b3231cc93f3269738a9b35bd566e2041e`.
The builder also checks each raw unit immediately after native compilation.
A mismatch is a failure with the actual image and receipt retained. It never
updates the expected hash to accept a different compiler output.

The original companion driver supports initialize, batch and sealed variants.
The mandatory cost-sequence companion reuses the original parameterized
component builder and complete native protocol. Its object/link helpers and
the five original adapter-binding helpers are isolated in separate modules;
the current native-filter generator is not replaced.

`docs/HIA_NATIVE_STORE_V95_SOURCE_IDENTITY.json` records the historical byte
identities of 46 unchanged files and the canonical Python 3.14 AST identities
of 17 reused helper functions. This inventory is source evidence, not native
qualification. There are 38 restored HIA programs including companions.

The recorded `helper_ast_runtime` identifies the historical AST display format,
not a Python 3.14-only host requirement. Hosts with `ast.dump(show_empty=...)`
select `False` explicitly. Older hosts serialize a deep copy after deleting
only actual empty list fields; the original parsed function is unchanged.
Optional `None`, `False`, zero and every nonempty field remain untouched.
The complete signature, decorators and body must still match the original
17 AST digests, and all 46 byte pins remain unchanged. Current cold admission
separately binds the complete helper module bytes. This compatibility check
does not run a Store or establish native qualification.

## Source and Core controls

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_native_store_source
```

These controls verify the unchanged source inventory, admit all 38 programs
with the independent current Core verifier, inspect the four original packer
bindings, reject changed plan bytes and filter bounds, and require all native
companions and the three original test bodies. Synthetic source fixtures test
refusal/setup only and do not qualify native execution.

## Complete native build and runtime gate

First complete a fresh cold replay for the entire integrated source closure.
The old 180-second qualification, 3-second cleanup and two-worker limits are
unchanged. The actual compiler observation controls remain a separate native
gate against that same current cold compiler.

```sh
python -B tools/qualify_hia_native_store.py \
  --compiler /absolute/current-cold.cold/qualification.evidence/B3.image.bin \
  --cold-report /absolute/current-cold.json \
  --output /absolute/new-native-store-evidence
```

The qualifier admits all inputs before creating its output, checks the original
source identities, invokes the original Store and companion builders, and runs
exactly the three original `NativeStoreArgv` tests. Initializer, batch,
cost-sequence and all four modules are mandatory. A skip, incomplete suite,
expected failure or changed artifact/source closure is a failed qualification.

The original cases cover initialization refusal without replacing existing
names; rollback and durable commit; query and fresh-process reopen; three WAL
corruptions rejected without state changes; malformed batch frames, symlinks,
lock contention and duplicate publication; and a cost high-water mark of 128
followed by the next native sequence value 129. Test bodies and their 3-second
subprocess limits are unchanged. The wrapper retains checked inputs/outputs
from the original `run_native` implementation; the original direct batch
refusal assertions also still run. Temporary test state is cleaned by the
original tests, while build images, receipts, call captures and the test log
remain under the explicit output directory.

Only a complete real pass produces `NATIVE_STORE_DIRECT_PASS` and sets
`native_store_engine_qualified` to true. The result always keeps
`public_agent_backend_qualified`, `default_sqlite_replaced`,
`current_v4_artifact_replaced` and `release_promoted` false. No source test or
build-only result substitutes for that gate.

## Unchanged capacity and historical reproduction

Compiler calls retain their original 1 MiB output/workspace, 20-second wall and
10-second CPU budgets. The four Store module workspaces remain 65,536,
196,608, 4,096 and 32,768 bytes; their original output capacities remain
131,072, 131,072, zero and 131,072. The historical component linker separately
retains its original 8 MiB output and 16 MiB workspace. None of these budgets
is enlarged for this migration.

The restored plan rebaser selects the closed compiler observation API and
compares checked source-order function rows. It currently supports only
`--check`, with the same matching-cold compiler supplied as both compiler
arguments. The prior arbitrary workspace-offset parameter is removed.
Optimized Python is rejected before output creation so the original rebaser's
assertion-based pin and span checks cannot be disabled.

```sh
python -B tools/rebase_hia_agent_store_plan.py \
  --previous-compiler /absolute/current-B3.image.bin \
  --compiler /absolute/current-B3.image.bin \
  --cold-report /absolute/current-cold.json \
  --output /absolute/new-original-plan-check --check
```

The same-compiler check must reproduce the original plan, filter, packer and
adapter exactly. A different historical compiler requires a separate actual
historical source binding; it cannot borrow the current compiler source
identity. The regular build never invokes the rebaser or consumes its output.

Public Agent backend selection, installed release integration, the original
typed transport/worker replay controls and required artifact companions remain
subsequent work. No default runtime activation or old-stack deletion is implied
by this isolated Store restoration.
