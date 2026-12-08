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

## Published-source reproduction

The complete clean published source
`e743173d51447766ff8ef018d68831db54bd7086`, tree
`03498b8b12146429cbfa38f609f6446aad8af795`, was separately rebuilt from a fresh
x86 seed and replayed on the same physical Android target. Its target campaign
passed in 30.583934 seconds with 31 native invocations, ten native negative
controls, 361 recorded commands and 91 complete retained target files. The
complete target report is 330,516 bytes, SHA-256
`5ef32905710fc837a760fe515c57b3806c961be3939da0df235b2d9edc5a568f`.
The complete source commit, tree and clean status agree before and after both
seed construction and target execution. This remains the appended-function
witness described above; it is not the stronger code-generator mutation below.

## Real code-generator propagation and Core JSON reconstruction

`tools/qualify_hia_aarch64_target_codegen_closure.py` adds a separate physical
campaign. It requires the complete hash of a successful predecessor report,
the same exact clean source commit/tree, the same explicitly selected physical
serial, the complete closed source domain, and all actual predecessor image
bytes. It does not reinterpret an old source's evidence as a new source's cold
qualification.

The mutation changes one actual AArch64 instruction authored by HIA function
`f13`: `SUB SP,SP,#64` (`0xd10103ff`) becomes `SUB SP,SP,#80`
(`0xd10143ff`). The first resulting compiler D1 has the original outer wrapper
but the changed encoder body. D1 emits D2 with the 80-byte wrapper; D2 emits an
identical D3. D1 must differ from D2, D2 must equal D3, and the changed compiler
must differ from the original B3. Recompiling the original source takes two
generations to restore the exact original flat and executable B3 bytes.

This extra reservation preserves the wrapper's frame discipline. It saves
x29/x30, sets x29 to the saved frame address, and addresses its argument/result
slots relative to x29. Both 64 and 80 preserve 16-byte stack alignment. Its
epilogue restores the stack using `mov sp,x29; ldp x29,x30,[sp],#16; ret`; it
does not add a stale 64-byte amount to SP. The unchanged wrapper restores the
caller frame independently of this extra 16-byte reservation.

Original and changed compilers must emit a new transform program differing
only in the four bytes of that wrapper instruction. Both actual native
programs are executed and must produce the same independently expected output.
The campaign then uses target B3 to compile the full HIA Core JSON frontend
and the existing HIA Core JSON host4 packer. Target P1 wraps the latter, and
that target-built packer produces the complete frontend/compiler executable.
The host supplies only the declared length/profile frame and complete actual
target component bytes.

The resulting Core JSON executable must itself compile a new typed JSON
program. Its complete AArch64 ELF object must equal the object compiled from
the matching direct HIA assembly, and its text must equal the direct flat
image. Target P1 wraps that text and the generated program actually executes.
Invalid JSON, a future schema, a mismatched output profile, and an unknown
opcode must all return actual exit 2 with no output bytes.

```sh
python -m tools.qualify_hia_aarch64_target_codegen_closure \
  --source /absolute/exact-clean-source \
  --source-commit EXACT_PUBLISHED_COMMIT \
  --source-tree EXACT_PUBLISHED_TREE \
  --base-report /absolute/new-target-evidence/REPORT.json \
  --base-report-sha256 COMPLETE_PHYSICAL_REPORT_SHA256 \
  --adb /absolute/path/to/adb \
  --serial OBSERVED_PHYSICAL_SERIAL \
  --output /absolute/new-codegen-evidence
```

The initial development observer executed this campaign against the exact
published `e743173d` source and its actual physical B3/P1 in 24.609967 seconds:
29 native invocations, four native negative controls, 346 recorded commands
and 87 retained files. The 318,038-byte report has SHA-256
`5b38f122600996cf2cc37746c1a8e4df47aa01b10d7b0429074959c2a7392d9a`.
The target-built complete Core JSON executable is 2,895,188 bytes, SHA-256
`cb8ad87f48cc19ac8aa5b3e7313d254724ccd6c6a8dcadf8a53b5bc18506c047`.
These are explicit development-observer results. A later published observer
requires a fresh, accurately bound campaign before receiving the same claim.

## Independent repeated-call ABI oracle

`tools/qualify_hia_aarch64_codegen_abi.py` provides a separate test of the two
actual target-emitted transform images. Clang assembles only the independent
caller in `tests/hia_aarch64_codegen_abi_caller.S`. The complete original and
changed HIA images are included byte-for-byte; the observer rejects any image
change, undefined symbol or relocation. An explicit test-only ELF envelope
supplies separate RX code, RW data and a non-executable stack. No host linker
is used. Neither this caller nor its envelope is a compiler, seed, production
packer or installed artifact. The complete caller and embedded bytes are
retained in `llvm-objdump` output. AArch64 ELF mapping symbols mark the
`.incbin` ranges as data, so this output decodes the caller but prints the HIA
programs as `.word` records. It is complete byte evidence, not complete
instruction decoding of those programs. The separate literal-byte observer
below closes that inspection gap.

One physical process calls each actual image 1,024 times, for 2,048 checked
calls. After every call it checks the exact original SP, its 16-byte alignment,
unchanged x18, x19 through x29, the lower 64 bits of v8 through v15, the returned
value, actual output bytes and an output trailing canary. The caller reports
the completed count in its actual stdout. Separate explicit negative callers
alter SP or x19 after a call; they must take the real exit-10 and exit-12
rejection paths with empty stdout. This tests the checker's relevant failure
paths instead of treating a single subprocess return as stack evidence.

```sh
python -m tools.qualify_hia_aarch64_codegen_abi \
  --source /absolute/exact-clean-source \
  --source-commit EXACT_PUBLISHED_COMMIT \
  --source-tree EXACT_PUBLISHED_TREE \
  --codegen-report /absolute/new-codegen-evidence/REPORT.json \
  --codegen-report-sha256 COMPLETE_CODEGEN_REPORT_SHA256 \
  --clang /absolute/observed/clang \
  --objdump /absolute/observed/llvm-objdump \
  --adb /absolute/path/to/adb \
  --serial OBSERVED_PHYSICAL_SERIAL \
  --output /absolute/new-abi-evidence
```

The initial development ABI observer completed all 2,048 checked physical
calls and both real negative controls in 5.484668 seconds. The caller sets and
reads back the same process limits, and each native invocation has the same
20-second timeout with actual exit-status propagation. Complete test inputs,
source identity, tool binaries, predecessor report and physical target identity
are checked again after execution. The whole cold, language coverage, public
caller, installed service and other-platform qualification gates remain open.

The original 65,544-byte development ABI report has SHA-256
`df3275479f36b66dc30bcb160b1d922716e921c33745714778100fc2c7afe8a3`.
Its three per-invocation `host_codegen_used: false` fields were inherited from
the shared target observer and are inaccurate for construction of the
independent caller. Its top-level fields correctly disclose Clang's caller-only
role and the unchanged HIA images. That raw development record is retained
unchanged. The current ABI observer records `host_codegen_used: true`, limits
that scope to independent test-caller assembly, and separately records that the
actual target-generated HIA images were not modified by the host. A new public
campaign must retain these corrected fields in its own source-bound report.

## Complete literal-byte instruction decoding

`tools/qualify_hia_aarch64_literal_decode.py` invokes an independently supplied
LLVM MC on complete pinned AArch64 bytes, without ELF mapping-symbol hints.
Every accepted line must name a decoded instruction and contain four concrete
encoding bytes. Concatenating those encodings must reproduce the entire
original image exactly. Opaque data directives, unknown instructions,
unparsed lines, missing words, reordered bytes and duplicate words are refused.
LLVM can return zero while diagnosing an invalid instruction, so any stderr
also rejects the result.

Inputs are bounded, single-link regular files, read with nonblocking and
no-follow flags and checked for identity changes. Each decoder command has a
20-second timeout and a 64 MiB per-output-file child file-size limit. Output
goes directly to retained files instead of unbounded in-memory pipes. Reaching
the limit rejects the command even if its process exits zero; timeout output
is retained. The tool never executes or changes the target image. These are
inspection controls, not an ISA proof or a hostile-tool sandbox.

```sh
python -m tools.qualify_hia_aarch64_literal_decode \
  --image /absolute/actual-target-emitted.flat \
  --image-sha256 COMPLETE_IMAGE_SHA256 \
  --llvm-mc /absolute/observed/llvm-mc \
  --llvm-mc-sha256 COMPLETE_LLVM_MC_SHA256 \
  --output /absolute/new-literal-decode-evidence
```

An independent audit observer applied this check to the two complete
7,392-byte transform images actually generated by the published
`84b472b84880e1e58ef35a5271104f9c8f0f5166` physical-target campaign. Both
images decoded to 1,848 instructions and reconstructed their original bytes.
The two 288-byte wrapper ranges each decoded to 72 instructions, including
the respective 64-byte and 80-byte stack reservations and frame-pointer-based
restoration. Invalid all-ones instruction words, alone and after a valid
prefix, produced actual LLVM diagnostics and were rejected despite LLVM's
zero process exit. LLVM 21's decoder executable had SHA-256
`500b83140384a0b1c997ea0c9caac21557fc5cd6a8d2374d823c46043eb3f6ad`.

That audit's successful 8,861-byte report has SHA-256
`27327e9575051f998bb93a117224119675be131ff912999d979ce475ccafac66`.
Its two earlier observer-parser failures on LLVM's immediate-value comments
are retained separately; they were not HIA execution failures. The literal
observer complements the physical campaign and does not transfer that
campaign's source qualification to a different revision. It does not close
whole-cold, installed-service, general-language or other-platform gates.
