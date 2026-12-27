# Linking and executing pair8 with HIA

[The static replay](cold_static.py) uses the existing
[HIA static linker](../../docs/HIA_NATIVE_ELF_LINKER.md) on two native
HIA-produced ELF objects. One defines `calculate`. The other defines a
zero-argument function `entry` that calls `calculate` and checks its
32-bit return value. The kernel executes the resulting Linux x86-64
ET_EXEC images. This experiment uses no GNU ld, C compiler, assembler,
libc startup or dynamic loader for the generated programs.

## Correction to the archived run

The [original receipt](cold-static.json) is preserved byte for byte. Its
`valid.0000.native_wire_sha256` identifies the final malformed alignment
request sent to the linker (`c003fc61…`). The original driver reused its
parser variable for that loop. The [native front-end run](native-front.json)
records the matching v2 wire as
`95c5f145244c6cec37d6ad40a2371e983434b425692bd964fc288c7d3af29a8e`.
Comparing the twelve v2 inputs locates exactly one different field among
the 48 source, wire, Core and leaf identities. Treat the historical PASS
as insufficient evidence for the complete wire inventory.

The driver now keeps these requests separate and checks the full inventory
before returning a result. Its pinned digest covers compact, sorted JSON
mapping each request to the array of v2 source digest, wire digest, Core
digest and leaf hex from the front-end run. The regression requires the
original mismatch to be detected. New runs record actual exit codes in
the order of the executable digests. Keep new results separate from the
immutable fixture. [The static proof](STATIC_PROOF.md) pins the executable
inventory separately. Its claims do not depend on the erroneous wire field.

## Independent follow-up

[The reconstruction](vm_frontend_inventory.py) runs the HIA assembly
frontend, descriptor selector, machine encoder and object writer in the
Core VM. It rebuilds all 12 wire byte strings from v2 sources, checks
the parsed Core against independent hosted admission and reproduces
the exact 1,469-byte alignment refusal frame. The two wire digests for
the first case are listed in [the new evidence](vm-frontend-inventory.json).
The old receipt remains unchanged.

With `--execute`, a second path in [static_images.py](static_images.py)
uses the same checked corpus to regenerate all 192 static images with
the VM. It checks the pinned inventory before yielding each case. The
driver compares that case to its exact historical digest again, seals
the bytes, runs the executable under Linux x86-64, and records the exit
codes in the same order as the original image digests. Two runs on a
second Linux x86-64 host with CPython 3.14.4 produced byte-identical
reports. This adds independent VM and Linux evidence. The corrected
B3-based control driver still requires its own fresh cold replay.

```sh
set -eu
d=experiments/hia_pair_select8
python3 -I -B "$d/vm_frontend_inventory.py" --execute | cmp - "$d/vm-frontend-inventory.json"
```

## Reproduce

Use a trusted Linux x86-64 checkout with CPython 3.12 and the intact
cold receipt, evidence directory and independently recorded digest
described in [the encoder replay](COLD_NATIVE.md).

```sh
set -eu
d=experiments/hia_pair_select8
work=$(mktemp -d)
python -I -B "$d/test_cold_static.py" -v
python -I -B "$d/cold_static.py" --cold "$COLD" --cold-sha256 "$COLD_SHA256" > "$work/native.json"
python -I -B "$d/test_cold_static.py" --native-audit --cold "$COLD" --cold-sha256 "$COLD_SHA256" > "$work/audit.json"
cmp "$work/native.json" "$work/audit.json"
```

[The recorded result](cold-static.json) uses the e34644b cold compiler
support manifest. Its cold receipt and driver hashes identify a specific
local replay. A new successful cold run has its own receipt identity.
The source of each new object writer is checked separately. Neither
writer was part of the prior compiler qualification. The selector source is
pinned separately as well.

## From source to an executable

1. The cold admission code checks B3, its generation chain, phase reports
   and archives, source manifest and native observer. B3 compiles the
   [assembly frontend](../../examples/hia_bootstrap/assembly_core_frontend.hepta),
   [native selector](selector/README.md), pair8 encoder, [leaf object writer](COLD_ELF.md) and
   [caller object writer](entry_calculate8.hepta) twice with distinct
   workspace fills. Both results for each program must match its
   independently recorded executable identity.
2. [The existing linker builder](../../tools/build_hia_elf_linker.py)
   compiles the HIA static linker and HIA filter packer with the same
   admitted B3. The packer emits a pinned standalone linker executable.
3. The HIA assembly frontend reads v2 text and produces primitive Core
   JSON. The HIA selector parses that wire and emits a two-byte descriptor.
   An independent host check must agree on the Core and descriptor.
   The native encoder consumes that descriptor and emits eight bytes. Their values must
   match the selected Lean literal. The native leaf writer emits the
   664-byte calculate object. Its digest must match the reviewed object
   for that Core. This path never calls the hosted object or link controls.
4. The native caller writer accepts only three one-byte flags. It emits
   a 752-byte object with an undefined calculate symbol and one
   R_X86_64_PLT32 relocation at text offset 15 with addend −4. The
   eight object identities were checked against the separate hosted
   writer during fixture development. Runtime pins all eight identities.
   The HIA linker parses the two objects, resolves that symbol, applies
   the relocation and writes the executable in either object order.

## ABI and return checks

The entry writer specializes the fixed layout of the leaf writer and
reuses its HIA section-header routine. The scalar-module slot ABI uses
buffer addresses for calls and a separate symbol namespace. This caller
instead uses the System V integer ABI required by calculate.

The linker startup aligns RSP to 16 bytes, then calls entry. Entry
subtracts eight bytes before the second call and restores them after it.
It passes the two u32 arguments in EDI and ESI. The two candidate words
are 0x0000002d and 0x8000002d. The sign bit changes while every low
byte stays the same. Comparing the entire EAX result is essential because
Linux reports only the low exit byte. Entry uses CMP, SETE and MOVZX,
then adds 64. An exact match exits 65. Flipping the expected high bit
must produce 64. Both outcomes are checked with empty stdout and stderr.

For each input Core, a bounded Core VM evaluation and an independent
unsigned comparison agree on each of the two strict orders and both
equal pairs. For each case the replay tests both the correct and
deliberately incorrect expectation, in both object orders. This yields
12 × 4 × 2 × 2 distinct files and real executions, with 96 of each exit
status. In the JSON, executable digests follow the listed input flag
pairs, then correct and incorrect expectations, then entry-first and
leaf-first order.

Before every execution, the checker verifies all 4,096 bytes. It checks
the ELF header, three segments, RX code and non-executable stack, startup
instructions, both signed call destinations, exact caller operations and
immediates, the exact eight-byte leaf and zero padding. File offsets are
shown below. The startup call instruction is always at byte 238.

| Order | Entry | Entry call | Signed displacement | Calculate |
| --- | ---: | ---: | ---: | ---: |
| Entry first | 256 | 270 | +29 | 304 |
| Leaf first | 272 | 286 | −35 | 256 |

## Negative controls and limits

Eight malformed caller descriptors and fourteen malformed linker
requests must exit 2 with no output. The [tests](test_cold_static.py)
also reproduce a complete pair of images through the VM, compare their
hashes with the native results, and reject a one-bit change at every
byte position in both files. The 8,192 changed files are never executed.

The optional audit uses a fresh Python process, clears the driver's
tool search path, disables both hosted link helpers and checks the
driver's launch events. It observes three isolated Python build children
and 472 sealed-program launches, including ten compiler observations,
twelve assembly parses, twelve selections,
sixteen caller writes or refusals, twelve encodes, twelve leaf writes,
206 linker invocations and 192 linked-program executions. This is a
driver-level audit. It gives no kernel-level trace of descendants.

Python still handles independent Core admission, test cases, process
supervision, independent checks and evidence. The checks are specific to
these programs and layouts. The earlier shared-image SMT obligations
do not cover this static startup and caller. The experiment grants no
general execution authority and makes no change to installed producers,
default backends or the Agent.
