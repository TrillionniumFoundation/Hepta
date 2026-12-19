# Current native ABI Store: unfiltered version 1

`hepta.hia.native-store-current-abi-unfiltered.v1` builds all 25 original Store
HIA bodies with the current cold-qualified native compiler. It runs the same
three `NativeStoreArgv` transaction methods as the original Store gate. The
historical v95 byte-reproduction command remains a separate mandatory check;
its result is preserved independently.

## Why the profiles have separate byte identities

The historical v95 compiler uses a bounded-recursion calling convention:
its function entry checks an RDX depth/stack budget, keeps that budget at
`RBP-16`, and reserves a frame suffix of 640 bytes. The current compiler's
DAG/direct-tail-self profile uses a 576-byte suffix and a different entry
sequence. Its literal and immediate-shift emission also differs. Identical
source semantics therefore do not imply the historical machine-byte digest.

The original CI failure is retained: the current compiler produced a
148,587-byte `namespace_opener` image with SHA-256
`678c6ef01715a8b19d8549f8532532f1f9354eebeb3ae31027aa31301ff8e6bc`,
which differs from the unchanged v95 raw-image pin
`ede472088d3052c34b013c2c49bfea61b7d6b90fa6c561bc0b8836d62e155689`.
This version never substitutes the former digest for the latter.

## Construction and independent checks

The current version compiles every original Store application body without
word-filter replacement. This provides an explicit native reference whose
behavior and cost can be compared with future typed native optimizations.
It does not infer historical patch locations from an unrelated compiler.

The original HIA bundle packer produces each of the four modules. A separate
complete-byte oracle checks its 133-byte fixed header, all eight jump slots,
alignment padding and every copied application byte. The original module
roles, membership, output sizes and workspaces are retained. The host oracle
checks the native result; it does not supply the published module bytes.

The root syscall adapter keeps its instructions and private workspace layout.
Only the existing unit-table addresses and one producer-unit displacement
change. Both adapters are independently assembled, and their length and full
symbol map must agree. The HIA root packer's existing literal declarations are
checked against every original adapter byte before the changed address words
and binding digest are authored. The current native compiler compiles this
packer, which emits the complete executable. The original ELF placement check
then verifies the full header, adapter, relocations and application bytes.

Every build requires a completed matching cold report for the whole current
source closure. Every compile_stage call retains the existing 1 MiB output
and workspace, 10-second CPU and 20-second wall limits. No capacity is enlarged.
All native images, full compile receipts, generated adapter/packer sources,
module files, plan and build metadata are retained. All 46 original historical
files and the historical plan remain unchanged.

## Commands and pass conditions

Run the source/refusal controls first:

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_native_store_current_source
```

Then use a completed cold replay of the exact integrated source closure:

```sh
python -B tools/qualify_hia_native_store_current.py \
  --compiler /absolute/current-cold.cold/qualification.evidence/B3.image.bin \
  --cold-report /absolute/current-cold.json \
  --output /absolute/new-current-abi-store-evidence
```

The initializer, batch executable, cost-sequence companion and all four modules
are required. The three original method bodies test initialization refusal,
rollback, durable commit, query and fresh-process reopen, three WAL corruptions,
malformed and duplicate batches, symlink and lock refusal, and the sequence
transition from 128 to 129. Their original subprocess checks and three-second
limits remain unchanged. All methods must complete with zero failures, errors,
skips, expected failures and unexpected successes. Artifact identities and the
complete source closure are checked again afterwards.

Only this real completion yields `NATIVE_STORE_CURRENT_ABI_DIRECT_PASS`.
The report keeps `historical_v95_reproduced=false`, and it does not activate a
default Store or promote a release. Source checks alone never qualify runtime.

The original v95 command remains:

```sh
python -B tools/qualify_hia_native_store.py \
  --compiler /absolute/current-cold.cold/qualification.evidence/B3.image.bin \
  --cold-report /absolute/current-cold.json \
  --output /absolute/new-original-v95-evidence
```

It still rejects any mismatch with its historical byte pins. Full historical
reproduction requires its own actual historical compiler/source binding. A
current-version transaction pass cannot satisfy that distinct historical gate.
CI retains both artifacts and both exit statuses, so a historical failure
continues to make the complete original workflow fail.


## Historical reproduction uses the complete original source closure

The independent `HIA original v95 Store reproduction` workflow selects commit
`27549d17f7603646caacb91298291e1c3ff8c7e7`. Its original support contract binds
2,925 source files and the historical 640-byte private frame profile. The
external driver must run with isolated imports and must not overlay that
checkout with current compiler, builder or test modules:

```sh
python -I -S -B tools/qualify_hia_native_store_historical.py \
  --historical-root /absolute/original-v95-checkout \
  --output /absolute/new-original-v95-reproduction
```

This entry performs the complete original cold replay, builds the original
root and four modules, checks the original raw-unit/module/root byte pins,
builds the initializer, batch and cost-sequence companions, and executes the
same three original NativeStoreArgv methods. Every method and companion is
mandatory. A skip, expected failure, changed source, changed artifact or
incomplete result is a failure. The driver records its own identity and checks
the complete historical source closure before and after native execution.

There are three independent results:

| Check | Meaning of a pass |
| --- | --- |
| Current ABI Store transactions | The current compiler-built Store completes the original direct transaction controls. |
| Historical v95 reproduction | The exact historical compiler/source closure reproduces the original bytes and completes those controls. |
| Existing current-cold v95 byte gate | The current compiler satisfies the original historical raw-byte contract. |

The existing third check remains unchanged and can still fail while either
new lane passes. Neither new report changes that failure or claims that the
complete original pipeline is green. No Store is selected as the default and
no release is promoted by these commands.

The runtime cases retain their original subprocess calls and assertions. The
capture subclass records the calls through run_native; the two additional
refused_batch subprocess calls retain their original return-code and empty
output assertions. Captures are supporting evidence, not replacement tests.
