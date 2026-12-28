# Android ARM64 HIA static linker and four-tool fixed point

A physical arm64-v8a Android API 36 device linked and ran **41 static
ARM64 executables per trial**. For the reader, compiler, object writer
and static linker, generations 1, 2 and 3 had identical AArch64 text,
ELF objects and entire executable files. Two separate trials from
independently prepared seeds produced the same files. The second trial
also recorded every host process launch in the replay tree.

| Tool | Source bytes | HIA functions | Hosted seed text bytes | Device successor text bytes | Executable bytes | Executable SHA-256 prefix |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Reader | 47,745 | 15 | 80,796 | 54,192 | 65,536 | `635ee563866dbbde` |
| Compiler | 69,994 | 19 | 136,964 | 86,652 | 131,072 | `a41fe156af6ec00b` |
| Object writer | 24,960 | 12 | 37,808 | 25,972 | 65,536 | `d3d34c80ac536dd0` |
| Static linker | 85,455 | 20 | 131,672 | 96,440 | 131,072 | `60d1595c8b3eedc8` |

## Bootstrap boundary

[Preparation](prepare.py) runs once per fresh seed directory on Linux.
The repository's direct emitter produces four HIA seed objects. Clang
prepares the freestanding startup assembly and observer code. The hosted
linker links one executable, the first Android HIA linker. The eight
pinned files include this executable, the four objects, startup and two
observer objects. The [preparation manifest](prepared.json) preserves
commands and identities. Replays check every file before and after use.

[Replay](qualify_static.py) starts that one bootstrap executable and gives
it the three ELF objects for each requested program. It links the four
tools on Android. The new linker relinks its own object and reproduces its
entire executable. These four tools then consume their original HIA
sources. Each generation uses its predecessor's reader, compiler, object
writer and linker in that order. Every intermediate payload comes from
the preceding device process. The host compares the complete payload
with an independent reference before handing it on. Each new executable
comes from the phone's response and has to pass a byte comparison before
it can run.

During both replays a Python audit hook limited external program requests
to the pinned adb and read-only Git input commands. In trial 2, Linux
`strace` independently observed the replay process tree, including its
descendants. It recorded **1 Python, 60 Git and 728 adb executions**.
The 728 Python spawn events for adb are a second view of the same launches.
No host compiler, assembler or external linker was launched during replay.
Only executable hashes, counts and the hash of the launch order are kept
in the [trace receipt](trace.json). The trace excludes preparation,
the existing adb server and unrelated host processes.

Linux still controls sequencing, transports bytes, checks verified Core
and computes independent reference images. The pinned startup and
observer objects are reused. Cold start from source without the hosted
seed tools, a fully self-contained Android driver and the production
toolchain remain open. The experiment changes no default backend,
installed application, public ABI or release path.

## Static linker

[linker.hepta](linker.hepta) is a HIA v9 program with 303 blocks and
1,459 operations. [static.py](static.py) regenerates its exact text.
The [three existing tool sources](../hia_a64_self/README.md) and the
earlier Core checks stay unchanged. The linker accepts a 32-byte header
with an eight-byte tag and three little-endian 64-bit lengths followed
by the startup, observer and program ELF64 ET_REL files.

* `HIALINK1` binds the three-buffer entry `f0`. The three seed writer
  exports include `f2` and `f3` as additional wrappers.
* `HIALINK2` binds the scalar observer's `__hia_scalar` to a verified
  `hia_portable_*` fixture with a single complete public text symbol.
* Each section has an assigned role in this closed three-object format.
  The linker reads section sizes, symbols, definitions, relocations,
  instructions and addends from the inputs. It computes section starts,
  resolves references, checks relocation sites and writes new instruction
  fields. The independent [reference](reference.py) uses section names
  and symbol tables to reconstruct the entire executable.
* The ELF64 ET_EXEC base is `0x400000` with an entry at `0x4000f0`.
  The load segments have 64 KiB alignment. Text and constant data are RX.
  A separate RW segment has zero file bytes and supplies zeroed memory.
  GNU_STACK is RW. The file has no dynamic interpreter. The HIA text
  boundary symbols allow the observer to check its actual mapping before
  and after each successful batch.

Across 41 links the device applied 3,977 relocations per trial.

| AArch64 relocation | Sites |
| --- | ---: |
| CALL26 | 1,281 |
| ADR_PREL_PG_HI21 | 1,348 |
| ADD_ABS_LO12_NC | 546 |
| LDST8_ABS_LO12_NC | 720 |
| LDST64_ABS_LO12_NC | 82 |

Inputs are pinned, preverified programs with private section layouts and
known support objects. The linker assumes this producer contract. It
does not implement arbitrary ELF validation, dynamic linking, shared
objects, archive extraction or general linker-script semantics. The
ordinary tool profile limits program text to 576 KiB and each buffer
to 1 MiB. The linker needs at least 4,096 workspace bytes.

## What each trial checked

* Four initial device links, one self-relink, twelve ordinary generation
  products, five compiler edit and restoration products, eight additional
  HIA tools and eleven scalar programs account for all 41 images.
  All were invoked. The source edit replaces the call-result move with
  addition of zero. Two edited generations converge to a distinct fixed
  point. Reverting the source restores the original executable, which
  also compiles the original compiler again.
* There were 65 device processes, 440 tool invocations and 868 scalar
  invocations. The 440 include 175 expected refusals and six deliberate
  status-86 bounds or shift traps. The [22 linker controls](negative.py)
  ran against the bootstrap linker and generations 2 and 3. They cover
  malformed extents, section and machine changes, symbol and relocation
  errors, ABI mismatch and capacity failures. In 41 of the 175 refusals
  the output scratch region changed, including 21 late linker failures.
  Check the return code and discard these bytes. No rejected executable
  was saved for execution.
* The original packet reader, scalar lowering, instruction encoder and
  object container run on the phone. The instruction encoder independently
  generates all 31 fragments of one scalar program. Eleven scalar objects
  become eleven static executables. The host Core evaluator checks all
  868 inputs. The phone executes each vector with six integer argument
  slots. The receipts retain the ordered vector hashes and per-batch
  timings. The observer checks integer call preservation and private RX
  readback. No floating-point or SIMD ABI proof is claimed.
* The real partitioner reproduced all 62 held results across 8,209,909
  source bytes and 200,888 output bytes. The original 126-function
  selfhost compiler runs as an ARM64 executable and still produces
  Linux **x86-64** flat M3, executable and object outputs. This is a
  separate cross-target regression check.
* Only the bound hardware transport is used. Runs check the same boot,
  build and device before and after the test. Each session confirms that
  its own private directory and files were removed. No package is installed.

### Observed native call times

Milliseconds below sum device monotonic-clock readings around calls,
including the integer ABI observer. Transport, process startup and host
checks are outside this interval. The generation rows each include the
sixteen successful calls for the four original sources only.

| Work | Trial 1 | Trial 2 |
| --- | ---: | ---: |
| Generation 1 | 78.353 | 72.774 |
| Generation 2 | 91.835 | 87.577 |
| Generation 3 | 92.282 | 97.505 |
| All 41 successful link calls | 22.820 | 21.923 |
| All 62 partition requests | 828.157 | 815.146 |
| Original selfhost source to flat x86-64 M3 | 1,682.315 | 1,571.535 |

## Reproduction

For an offline check of both trials use the adjacent experiment evidence.
The [first receipt](results.json) and [second trial delta](second.json)
reconstruct the full second receipt exactly. Only clock readings and
the hashes of streams containing those readings can differ.

```sh
dir=experiments/hia_a64_static
python3 -IB "$dir/audit.py"
python3 -IB "$dir/test_evidence.py"
python3 -IB "$dir/repeat.py"
```

For a physical replay use a clean
[c462f37 checkout](https://github.com/TrillionniumFoundation/Hepta/commit/c462f377d6c8da77b61e2f1ede73a70ddd1b59a4)
as `ROOT`. Run from a separate export of the same revision with
`hepta/hia_v9_aarch64.py` and the experiment directories
`hia_native_partition`, `hia_v9_arm64`, `hia_compiler_android`,
`hia_a64_self` and `hia_a64_static` added. Use the pinned Linux x86-64
tools and a private manifest accepted by
`tools/qualify_hia_android_arm64_scalar.py` for one already authorized
physical ARM64 Android device. Keep all paths private and outside the
clean source checkout. The traced trial needs working Linux `strace`
for child processes. Raw trace arguments remain in a temporary private
directory during observation.

```sh
umask 077
dir=experiments/hia_a64_static
work=$(mktemp -d)
python3 -IB "$dir/prepare.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --output "$work/seed1"
python3 -IB "$dir/prepare.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --output "$work/seed2"
python3 -IB "$dir/qualify_static.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --seed "$work/seed1" --output "$work/trial1"
python3 -IB "$dir/trace.py" --root "$ROOT" --manifest "$TOOL_DEVICE_MANIFEST" --seed "$work/seed2" --output "$work/trial2"
python3 -IB "$dir/repeat.py" --compare "$work/trial1/results.json"
python3 -IB "$dir/repeat.py" --compare "$work/trial2/results.json"
```

The comparison requires the original platform and process profile. With
a prepared seed directory, the following checks run without a connected
device. They reconstruct both trials' static ELF files, complete link
request and response streams, scalar inputs and result vectors. The
extra tests inject synthetic process audit events without launching
those programs.

```sh
python3 -IB "$dir/audit.py" --root "$ROOT" --seed "$work/seed1"
python3 -IB "$dir/test_evidence.py" --root "$ROOT"
```
