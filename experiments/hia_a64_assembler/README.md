# A HIA assembler that emits its own ARM64 executable

[assembler.hepta](assembler.hepta) is a single 218,552-byte HIA v2 program.
Running the resulting static AArch64 ELF under QEMU on Linux with the original
source on standard input produces the same 327,680-byte ELF. Three generations
match. A one-line change to the instruction selected after a call changes the
first two results, stabilizes in the third, and two builds of the original
source restore the original executable.

The private profile is for **previously verified, numbered HIA**. Use the
[checked entry](checked.py) for a new source. The executable alone does not
implement full Core admission. The original QEMU trial used no phone. A separate physical replay is
recorded below. Neither observation qualifies an application installation
or a production release.

## How this works

- The [authoring aid](arm_source.py) combines the repository's HIA v2
  expander, the private [ARM64 reader and
  compiler](../hia_a64_native/README.md) and the
  [cold HIA ELF writer](../hia_a64_cold/README.md). The new entry reuses
  the [single-file filter](../hia_assembler_android/README.md) read and
  write loops with a single program call. HIA generates the caller's
  instructions, branches, ELF headers and payload.
- The expander strips instruction indentation while the numbered reader
  originally expected two spaces. This reader accepts both spellings. The
  last 32 bytes of the expansion area hold reader state. Four descriptor
  loads move past a read-only loop, bringing block parameter counts within
  the x86-64 assembler's existing limit of 16. Neither backend raises limits.
- Input, output and workspace are separate. Source and program input are
  bounded at 1 MiB. Expanded source is bounded at 1 MiB minus 32 bytes,
  SSA at 858,112 bytes and machine text at 786,432 bytes. The ELF has RX and
  RW segments aligned at 64 KiB and a non-executable stack. The generated
  filter calls f0(readbuf, mutbuf, mutbuf) and treats the u32 result as
  output length. It rejects a length above 1 MiB. A zero result is valid.
- The profile supports numbered f0, f1, ... functions, b0 entry blocks and
  numbered SSA values, v8/v9 types and the existing bounded operation set.
  It uses a private calling convention. The native reader assumes earlier
  Core verification, including effect, type and resource checks. Its
  structural rejection tests do not establish safety of arbitrary inputs.

## Rebuild without a Python bootstrap

On Linux x86-64 provide the original [Linux standalone HIA
assembler](../../examples/hia_assembler/README.md), a trusted qemu-aarch64
installation and a new directory outside this checkout. Run from the root.

~~~sh
A=experiments/hia_a64_assembler
bash "$A/rebuild.sh" "$HIA_AS_NATIVE" "$QEMU_AARCH64" "$FRESH"
~~~

This path uses Bash and standard Linux utilities to control the processes.
It checks the seed and two fixed input files. The x86 assembler translates
the source into an x86-64 to ARM64 compiler. That compiler reads the same
source to produce stage0. Each of stage0 through stage2 then runs under QEMU,
reading the same HIA file to emit its successor. The script checks every
product before use. It runs the stage3-built [toggle.hepta](toggle.hepta)
twice on a known input. The assembler and the generated ELF use no external
assembler, linker, dynamic loader or Python interpreter.

## Independent checks and replay

With Python 3.12, project dependencies and a separate external directory,
the [qualification driver](qualify_arm.py) also boots the first executable
by interpreting the checked HIA program on its own v2 input. That path uses
57,105,305 interpreted steps. A separate reference traverses admitted Core
and encodes AArch64, then checks the complete executable before use. It
shares the caller description and target conventions. The qualification
exercises v2, canonical v1 and v2 as consecutive inputs.

~~~sh
python3 -IB "$A/test_arm_assembler.py" -v
python3 -IB "$A/qualify_arm.py" --qemu "$QEMU_AARCH64" --out "$NEW_OUTPUT" \
    --linux-assembler "$HIA_AS_NATIVE" --android-assembler "$PHONE_ASSEMBLER"
~~~

Both assembler options are optional. The full [observation](observation.json)
used both, including a previously recovered Android-hosted executable running
under QEMU. The Linux x86-64 and ARM64 executables each ran the same toggle
source on five inputs, including empty data, all byte values and 1 MiB.
The two-pass round trips match the original and the intermediate bytes
match an independent XOR calculation. Ten expected refusal cases produced
no bytes. Two complete 52-call runs yielded identical observations and files.

| Product | Bytes | SHA-256 |
| --- | ---: | --- |
| ARM64 to ARM64 assembler | 327680 | 8356f88cd3de729e090564c24e406d8831cd4f73a46eeb3451258f606a8a1376 |
| Linux x86-64 to ARM64 assembler | 328034 | 6b0621d599d2afb6d949976ed8859983db7d43544a4637c5fd204a155bc37275 |
| ARM64 to x86-64 v1 compiler | 655360 | f980728c96d185bc41fe470976af50e37c40d70b277fef7e2c7db612c678b01f |
| Original x86-64 flat B3 | 628108 | b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96 |

Stage3 compiles the original [selfhost.hepta](../../examples/hia_bootstrap/selfhost.hepta)
into the ARM64 to x86-64 compiler. In the private replay the caller treats
that specific tool's return value as its emitted byte count. Running the
tool recovers B3 as well as the x86-64 to ARM64 assembler from canonical v1.
The two optional assemblers independently reproduce that x86-64 executable
from both the v1 and v2 sources. The ARM64 result remains an experimental
Linux syscall executable. This trial makes no claim about real Android
execution of this new tool, iOS, application delivery, or all HIA programs.

## Checking a new filter

The checked entry accepts only the explicit selfhost_exec module, verifies
the source on the host, invokes a pinned assembler and compares all returned
bytes to its independent reference. It never runs the returned executable.
The host, source checkout, subprocess environment and QEMU remain trusted.
Use an external fresh path, check the exit code and discard any partial file
after a failed command.

~~~sh
python3 -IB "$A/checked.py" --qemu "$QEMU_AARCH64" "$FRESH/stage3" \
    < "$A/toggle.hepta" > "$FRESH/checked-arm"
cmp "$FRESH/checked-arm" "$FRESH/toggle-arm"
python3 -IB "$A/checked.py" "$FRESH/x86-to-arm" \
    < "$A/assembler.hepta" > "$FRESH/checked-assembler"
cmp "$FRESH/checked-assembler" "$FRESH/stage3"
~~~

## Original assembly corpus

Use the [corpus driver](corpus.py) with the 512 tracked .hepta paths of
this experiment, a private clean checkout and the rebuilt stage3 executable.

```sh
python3 -IB experiments/hia_a64_assembler/corpus.py "$SOURCE" "$FRESH/stage3" "$QEMU_AARCH64"
```

The [snapshot](corpus.json) compares 456 assembly files and keeps 56 Core
JSON inputs separate. The host reference excluded 86 inputs. Of the
remaining 370, 368 ARM outputs matched exactly over 70,909,952 bytes and
two inputs were refused by the native reader. The report lists both
refusals and all exclusions. Its tree field describes the original test
index. Compare rows_sha256 to reproduce the input/output observations.
Only 57 matches were explicit selfhost_exec programs. Other private
encodings have no general executable entry contract. This pass did not
invoke any corpus output or use a phone.

## Physical ARM64 replay

The later [USB observation](usb.json) used the original 8356f88c executable
and the same previously bound Android API 36 arm64-v8a development device.
Three independent phone processes read the original 218,552-byte v2 source,
each producing exactly the input executable. Generation three compiled
the toggle program. The phone ran it twice on each of five inputs up to
1 MiB, once to transform and once to restore. All 14 calls matched the
expected outputs. All five temporary directories were removed. No Android
package was installed or system configuration changed.

The [driver](usb_replay.py) requires the private device/tool manifest, prior
observation and original seed. Those machine-specific inputs stay private.
Use the original qualified Android source for the tool and device helpers
and the current experiment directory for the fixed HIA inputs. Device
execution does not validate general Core on Android.

## Module-name correction

The original reader missed two legal names containing upper-case letters.
The separate [candidate](mixed_case.py) accepts upper-case ASCII letters,
retains four invalid-name refusals and reproduces its own ARM64 executable
in three generations. It closes both previously reported reader refusals.
The [candidate corpus pass](mixed-case.json) runs under QEMU. All 370
admitted outputs agree byte for byte, and 86 inputs remain outside this
profile. The 370 include private encodings with no executable contract.

Use a clean 1aa6750f checkout as SOURCE to reproduce that exact inventory.

```sh
python3 -IB experiments/hia_a64_assembler/mixed_case.py "$SOURCE" \
  "$FRESH/stage3" "$QEMU_AARCH64" "$NEW_OUTPUT" \
  "$SOURCE/experiments/hia_a64_assembler/corpus.json"
```

The [follow-up physical trial](MOBILE.md) also generated the corrected
candidate on the phone and reproduced it three times. Sixteen process
launches and one wrong-update refusal reproduced the exact QEMU
transcript. The final choice returned to the original executable. These
observations involve private, temporary files and process-level restarts.
They do not establish package signing, a device reboot, disconnection
recovery or durable application updates.
