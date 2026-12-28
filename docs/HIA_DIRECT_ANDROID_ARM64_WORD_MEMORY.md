# Android arm64 direct word and checked-integer objects

`android-arm64-direct-object-hosted` is an explicit hosted object producer for
`aarch64-linux-android`. It verifies primitive Core v1–v9, calls the existing
reviewed A64 instruction selector, and publishes a new ELF64 relocatable object.
It has its own Android profile, source snapshot, admission and publication
owner. It does not call the Linux public producer or rename a Linux receipt.

```python
from hepta.hia_core_api import build_core

receipt = build_core(document, "/existing/output/program.o",
    backend="android-arm64-direct-object-hosted",
    target="aarch64-linux-android")
```

The hosted CLI exposes the same explicit backend/target pair. Synchronous
borrowed-byte entries use the existing explicit API option, for example
`foreign_buffer_exports=(("f0", 64),)`. The size is the admitted maximum extent
of each caller range. Pointer liveness, allocation size, exclusivity and lifetime
remain caller obligations; numeric guards do not establish provenance.

The A64 selector admits integer registers x0–x13 and the frame/link registers;
its private scratch registers are x14–x17. It does not allocate Android's
reserved x18 or x19–x28. Paired frames preserve x29/x30, public integer arguments
use the AAPCS64 register/stack convention, and all admitted frames are aligned.
The closed C import set is `abort`, `calloc`, `malloc`, `free`, `memset`, `memcpy`
and `memmove`. An external consumer must provide their declared semantics.
Machine plans remain unsupported: the existing Linux plan contract is not an
Android plan contract. No external compiler, assembler, linker or device is
used during HIA object emission.

This producer extends object production beyond the separate, unchanged finite
Android scalar profile. It does not enable Bionic/JNI/App packaging, an Android
MCP worker, selfhosting, FP/SIMD, varargs, TLS or whole-backend refinement.
Its object receipt explicitly leaves native execution unqualified.

## Finite physical-device qualification

`tools/qualify_hia_android_arm64_word_memory.py` consumes a complete source
manifest, the exact Git tree, pre-observed absolute tool binaries, one bound
Android hardware device, and frozen fixtures. It builds independent
freestanding consumers and runs them through the existing authorized ADB
transport. No emulator, phone UI, application or Bionic runtime participates.

| Retained cases | Calls | Observation |
| --- | ---: | --- |
| Original owned LE/BE u64 loads/stores | 186 | Values, probes, 186 allocations and releases, no live owners |
| Original borrowed LE/BE u64 loads/stores | 240 | Entire source/target/result allocations and every outer guard |
| Original word bounds failures | 40 | Requested abort, unchanged complete caller allocations, no allocation |
| Original integer arithmetic, cast, bool and loop requests | 249 | Independent Core VM result and actual normalized native result |
| Original arithmetic failures | 5 | Independent VM trap kind and observed native abort |

The word documents, caller assertions, input rows and expected output are
reused unchanged from `tools/hia_aarch64_word_memory_fixtures.py`. Arithmetic
functions and requests come from `tools/qualify_hia_program.py`; this gate
selects its pure arithmetic/bool/loop requests and five scalar failures. It
does not claim the omitted ownership, recursive-chain, returned-loan or
stack-argument cases were executed on Android.

There are 48 independent executables, 720 HIA calls, 675 normal returns and
45 terminal abort observations. The normal returns observe x0, unchanged x18,
all x19–x29 sentinels, and the restored aligned stack pointer. Terminal aborts
are reported separately; they are not counted as normal-return ABI passes.
The native abort observation does not independently distinguish the VM trap
kind. All original semantic assertions must pass in the independent caller.

Every HIA object contribution occupies a dedicated final RX `.hia_text`
section. An independent bounded ELF reader resolves only zero-addend
`R_AARCH64_CALL26` sites, checks all original function coordinates and imports,
and compares every final HIA byte with the original text plus those exact
relocations. Both before and after the calls, the device observer reads its
actual complete HIA text, reports it byte for byte, and reports one complete
readable/executable/private/nonwritable procfs mapping. The host compares that
output with the independently checked linked bytes. ELF segment permissions,
nonexecutable stack, static linkage and at least 16-KiB page alignment are
also checked; no interpreter, dynamic relocation or constructor is admitted.

The original whole budget is **240 seconds**, including source and fixture
checks, compilation, device identity, calls, collection and cleanup. **45
seconds are reserved inside that budget** for cleanup. Each native invocation
has the original 20-second command limit. Each consumer sets and reads back
10 seconds of CPU, 8 MiB of stack, no core dumps and a 20-second wall alarm.
The process-capture three-second reap reserve remains inside the same whole
deadline. Output and mapping reads are bounded. No limit is increased to make
a failure pass.

The runner creates one new private directory and removes only its exact known
files and directories. Device boot/build identity, complete executable hashes,
source tree, tools and fixture bytes must remain stable. PASS requires every
native terminal and confirmed cleanup. This is not a proof that arbitrary
detached descendants are contained or retired.

## Reproduction

Use an ordinary complete clean source export at the selected commit. Freeze
its full tracked file hash manifest and tree identity before the timed gate.
Prepare the fixture directory once from that same source:

```python
from pathlib import Path
from tools.hia_android_word_fixtures import fixture_files, scenarios

destination = Path("/existing/evidence/android-word-fixtures")
destination.mkdir()
for name, raw in fixture_files(scenarios()).items():
    (destination / name).write_bytes(raw)
```

Run with Python `-IB`, a task-owned writable `TMPDIR`, and the pre-observed
device/tool manifest. Keep fixtures, temporary files and output outside the
exact source tree. The directory name below must be new for each run.

```sh
python -IB tools/qualify_hia_android_arm64_word_memory.py \
  --source-manifest /existing/evidence/source-manifest.json \
  --source-tree EXACT_GIT_TREE \
  --tool-device-manifest /existing/evidence/tool-device-manifest.json \
  --fixtures /existing/evidence/android-word-fixtures \
  --output /existing/evidence/android-word-run \
  --device-directory /data/local/tmp/hepta-hia-android-word-unique-run-identifier
```

Source controls run through the normal no-skip CI gate:

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_android_arm64_word_memory
```

Source controls, a successful cross-link and physical-device execution are
separate observations. Only a completed same-source native summary supplies
the finite device result; none is inferred from the presence of this document.
