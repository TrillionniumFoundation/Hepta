# Bounded AArch64 target self-bootstrap

The AArch64 HIA compiler can now consume its own HIA assembly and publish an
executable successor on a physical Android device. The new flat byte transport
and HIA packer are separate development components. They preserve the retained
compiler's input, semantic, workspace, CPU and process limits.

This closes the previously missing target-machine compiler/packer cycle for
the explicit **4 MiB host construction profile**. It does not qualify the
original 1 MiB host profile, the complete source cold workflow, installed MCP
delivery, a GNU/Linux board, Apple platforms, or arbitrary submitted native
programs.

## Translation and publication ownership

`examples/hia_bootstrap/selfhost_aarch64_host4.hepta` is unchanged. Its HIA
scanner, admission/checker, AArch64 encoder and output writer produce flat
machine images. The new
`examples/hia_bootstrap/flat_cli_aarch64_host4_packer.hepta` writes the complete
ELF header, fixed syscall adapter, branch to the actual supplied image, and
the image itself. The adapter uses a read/execute image mapping, a separate
read/write anonymous mapping, and a non-executable stack.

The fixed adapter transports bytes, calls the borrowed-buffer ABI and writes
the successful result. It performs no HIA parsing, semantic analysis,
optimization, machine-code generation or relocation. It sets and reads back
the original process limits before mapping memory or reading compiler input.
The complete adapter instruction sequence is available as explicit literal
AArch64 words and as an independent assembler-oracle listing.

Python is used to author source, construct the first seed, orchestrate the
experiment, record bytes and compare results. It is absent from the target
compiler and target packer processes. The qualification controller imports
only the Python standard library; no HIA compiler, parser or emitter runs in
the target succession path.

| Stage | Executed on | Translation owner | Produced artifact |
| --- | --- | --- | --- |
| Initial x86 B0 | Linux x86-64 construction host | Explicit Python direct emitter and seed linker | First trusted x86 native compiler |
| x86 B1, B2, B3 | Linux x86-64 construction host | Actual native HIA predecessor | Fresh equal x86 compiler images |
| Initial cross compiler and packer | Linux x86-64 construction host | Fresh native x86 B3 | Native HIA A64-output compiler and HIA ELF packer |
| C0 and P0 | Linux x86-64 construction host | Native HIA cross compiler and HIA packer | AArch64 compiler and packer seeds |
| B1, B2, B3 | Physical Android AArch64 | Actual target predecessor and native HIA P0 | Target-generated flat compiler and runnable ELF |
| P1 | Physical Android AArch64 | Target B3 and native HIA P0 | Target-generated native HIA packer |
| M1, M2, M3 | Physical Android AArch64 | Actual target predecessor and target-generated P1 | Changed-source compiler fixed point |
| New program | Physical Android AArch64 | Target B3 / M3 and target-generated P1 | Executed byte-transform application |

The initial seed remains an explicit trust boundary. Byte fixed points and
changed-source witnesses do not prove a universal absence of malicious seeds,
compiler bugs, hardware faults or operating-system defects.

## Preserved bounds and failure behavior

| Bound | Value |
| --- | ---: |
| HIA compiler source | 1 MiB |
| HIA compiler workspace | 1 MiB |
| Core functions / blocks / instructions | 128 / 1536 / 8192 |
| Native flat image and output capacity | 4 MiB |
| Packer input including 32-byte frame | 4 MiB |
| Native executable including adapter | 4 MiB |
| Native CPU | 10 seconds |
| Native wall timeout | 20 seconds |
| Address space | 256 MiB |
| Stack | 8 MiB |
| File size | 16 MiB |
| File descriptors | 32 |
| Controller command capture | 30 seconds |
| Complete target work envelope | 600 seconds |

The raw byte filter can receive a packer frame up to 4 MiB. The compiler
continues to reject source above its own unchanged 1 MiB source limit. The
packer envelope includes the adapter, so not every 4 MiB flat image fits into
a 4 MiB executable. Both boundaries are checked before output publication.

The frame uses retained magic `HIAAHC04`, a flat-image length, a zero reserved
word, and a distinct profile tag `2`. The original two-image host4 packer uses
tag `1` and is unchanged. Old-profile and nonzero-reserved frames are negative
controls. The adapter reports invalid input as exit 2, capacity exhaustion as
exit 3, I/O failure as exit 4, and unexpected arguments as exit 64. Rejected
invocations must produce no stdout bytes.

## Reproduce

Use a clean checkout containing these files, a Linux x86-64 Python environment
supporting the retained native seed tooling, and `ld` for the explicit B0 seed
boundary. Each output path must be new.

```sh
python -m tools.build_hia_aarch64_target_selfbootstrap --output /absolute/new-seed
```

The builder retains the actual B0 receipt, every native invocation, all source
requests, complete result buffers, raw stdout/stderr, the source manifest, and
the final payload manifest. It must report `passed: true`. Compute the complete
SHA-256 of `/absolute/new-seed/REPORT.json`; it is required by the next command.

Connect the explicitly selected physical Android AArch64 device by USB. The
controller verifies `adb devices -l`, the supplied serial, the native ABI and
the emulator property. It creates a new UUID directory under
`/data/local/tmp`, changes only files in that directory, and does not alter
services, installed packages, signing policy, persistent security settings or
other experiments.

```sh
python -m tools.qualify_hia_aarch64_android_selfbootstrap \
  --seed /absolute/new-seed \
  --seed-report-sha256 COMPLETE_REPORT_SHA256 \
  --source-commit EXACT_PUBLISHED_COMMIT \
  --source-tree EXACT_PUBLISHED_TREE \
  --adb /absolute/path/to/adb \
  --serial OBSERVED_PHYSICAL_SERIAL \
  --output /absolute/new-target-evidence
```

Every device invocation uses `adb shell -T`. A real `/system/bin/false`
control verifies exit-status propagation before any compilation. The old
`adb exec-out` transport, which has previously hidden nonzero device exit
statuses, is never used. Every native invocation has a real `toybox timeout`
owner, no automatic retries, and full output retention. A controller timeout
marks the effect unknown and fails the run.

Before device effects, the observer requires the exact clean commit/tree from
both ends of seed construction and from the caller's explicit pins. Its source
domain is closed: deleting a manifest entry cannot omit that source check.
Payloads, metadata and source files are read as bounded, unchanged regular
files without symlink following or FIFO blocking. The complete profile is
compared canonically, including integer/boolean distinctions. The full clean
source identity is checked again after physical execution.

On success, all target inputs and outputs are hashed again, the controller,
adb executable, seed payload and source inputs are checked for unchanged
bytes, and only the newly created directory is removed after its owner token
is verified. All target artifacts remain in the evidence directory. A failed
run preserves its own target directory and reports the failure; it does not
convert a failed attempt into a successful retry.

## Required witnesses

The target qualification requires all of the following:

1. C0 consumes the unchanged compiler HIA source and emits B1. Native HIA P0
   packages B1; B1 executes and emits B2; B2 executes and emits B3. All complete
   flat and executable bytes equal the seed and each other.
2. B3 compiles the HIA packer source to P1. P1 equals P0, executes on the target,
   and repackages B3 to the same complete executable bytes.
3. A new emitted function is appended to the compiler source within the
   unchanged 128-function limit. B3 emits a different M1 image. Actual M1 and
   M2 execute to produce M2 and M3. All changed-source flat and ELF bytes agree.
4. M3 consumes the original source and reproduces the original compiler.
5. B3 and M3 compile a new byte-transform program to identical native images.
   Target P1 packages it, and the target executes it on actual input. The
   output must equal the independently calculated byte result.
6. Ten native negative controls preserve actual nonzero exit statuses and
   empty stdout: invalid HIA, source oversize, transport oversize, bad packer
   magic, the old packer profile, nonzero reserved data, misaligned image,
   executable capacity overflow, short application input and extra arguments.

## Initial physical execution

The development implementation was executed on the physical XT2551-3 Android
device (`arm64-v8a`, SDK 36). It passed in 26.089889 seconds, with 31 actual native
invocations, 10 native negative controls, 359 recorded adb commands and 91
complete retained files. The complete report SHA-256 is
`e2ae1367db77d9bfddad085f8401833cbf6a00a6144b8b56e473a6e108fd84cf`.

| Actual artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Original C0/B1/B2/B3 flat compiler | 2,085,056 | `6be0e3e3403899c93f8696d2f772fbe3f210d2e93900ebe3dede953bd5ecae83` |
| Original C0/B1/B2/B3 executable | 2,086,568 | `2c72e244369a6d4f9654376a9df48d219ac16395243a8b4d195c6eb163b1223d` |
| Changed M1/M2/M3 flat compiler | 2,085,240 | `e5195e0b49d5fcae29bcdd17f0064d4b9367f3c06eca020f15fb15554b8cd8f4` |
| Changed M1/M2/M3 executable | 2,086,752 | `fff16eb3e478805f0f8ed2f9b2a94d9ad14e05544971c8deef9d6016bfda3317` |
| Target-generated P1 flat HIA packer | 107,036 | `f7786d29ab7e777667e5786b6928b861384c8f66d6b07639d068992298f80555` |

The adapter's 1,336 instruction bytes were independently compared against a
Clang AArch64 assembly oracle, with no text relocations and exact equality.
The oracle object was never used as a compiler, packer, seed or target input.
This is evidence for the recorded development source and controller; a later
published source or changed observer needs its own accurately bound report.

The next delivery gates are a matching-source full AArch64 cold qualification,
full language and public-client coverage, native installed artifact selection,
source/custody and release verification, and qualification on the other
supported operating-system ABIs. These remain separate from this bounded
compiler/packer self-bootstrap result.
