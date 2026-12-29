# Rebuilding the word tools with HIA under Linux AArch64 emulation

This optional experiment starts with the three original HIA sources from
[the Android fixed point](../hia_a64_self/README.md). It recompiles those
sources for a private Linux process, extends their instruction set in HIA
and rebuilds the real [word parser](word_input.hepta) and
[AArch64 emitter](native_a64.hepta). The Linux run uses QEMU user mode.
It supplies no new evidence about installed software or physical devices.

## Replay

Use the same clean checkout, Python environment, linker, QEMU 10.2.1
and sibling files specified in [HIA_FRAMES.md](HIA_FRAMES.md). The base
source checkout tested here is `a3b05d17d91020620cb13b0b07c62a414d56752e`.
Keep the experiment directory with the two pinned x86-64 input reports
and the previous replay drivers. The output path is chosen by the caller.

```sh
python3 -IB "$WORD/bootstrap_word.py" --hepta "$ROOT" >bootstrap-word.json
```

[bootstrap_pins.json](bootstrap_pins.json) contains predictions made by
interpreting the HIA programs before the Linux replay. The script checks
each against a separate traversal of verified Core in
[bootstrap_reference.py](bootstrap_reference.py). That reference adapts
the existing [packet serializer](../hia_a64_self/packet.py) and
[encoder oracle](../hia_a64_self/oracle.py) to one extra operation.
The actual packet, text and complete ELF object must then match at
every generation. Only guest-produced bytes are passed between the
three stages and to the linker after seeding. The script checks every
byte of the linked private program, the AArch64 startup and any
relocated hosted code before use.

| Stage | Inputs | Products |
| --- | --- | --- |
| G0 | Original reader, compiler and writer | Three hosted Linux AArch64 seed objects |
| G1 | The same sources processed by G0 | The original HIA-built triple |
| G2 | Extended reader and compiler, unchanged writer processed by G1 | The first 32-tag triple |
| G3 | Three tool sources and three application sources processed by G2 | Rebuilt triple, parser, emitter and quotient probe |
| G4 | The same six sources processed by G3 | Independent regeneration and application replay |

The triple has byte-identical SSA, text and objects from G2 through G4.
The application comparison covers G3 and G4. Both comparisons include
the independently linked executable identities in this environment.
Each successor is built by running its predecessor under QEMU. No
successor binary is embedded in a seed.

## Added operation and checks

The original reader rejects both the quotient probe and the unmodified
emitter, which uses four checked divisions. The old compiler also rejects
the new packet. Compare [word_reader.hepta](word_reader.hepta) and
[word_compiler.hepta](word_compiler.hepta) with the original files to
review the extension. Reader function f14 recognizes exactly the new
spelling. Compiler functions f1, f2 and f18 admit tag 32 with width 64,
zero immediate and two operands, then emit CMP, a nonzero branch across
the trap and UDIV. The private packet carries widths without complete
types. The separate Core check requires unsigned u64 for this operation.

- [word_divide.hepta](word_divide.hepta) accepts two little-endian u64
  inputs and returns eight bytes. The 33 selected values give 1,056
  nonzero-divisor pairs. Their inputs followed by expected outputs hash
  to `61d9b1c9f61b6f12b980aef8ddb1325a113fb75b29c8434822f34d65a3906271`.
  Four zero divisors require exit_group(86) and zero output. AArch64
  UDIV alone would return zero. Two valid cases then run in a fresh process.
- The controls also require three spelling refusals, five malformed
  division packet refusals and two invalid writer envelope refusals.
- Each application generation reproduces 294 products for the same 42
  sources and another 28 for four renamed exports. It independently
  extracts the five object texts and the COFF library member. A total
  of 67 requests fail in the parser, six fail semantic checks in the
  emitter, and 265 direct bad packets fail there too. Two sequences
  verify recovery in a live guest.
- The private entry has no hosted extent wrapper. The oversized source
  reaches the HIA parser and returns its own u32 refusal. This accounts
  for the one different response digest compared with the six earlier
  [framed batches](emulate_frames.py).

## Boundary

[bootstrap_runner.py](bootstrap_runner.py) provides host orchestration,
the original hosted seed objects, a Linux startup encoder and static
linkage with LLD. The harness separately builds the existing HIA frame
codec with the hosted API. It also uses hosted Core verification and
canonical v2-to-v1 rendering before the strict numbered reader. The
private packet omits effects and nominal types. It must stay paired with
the checked source. No C compiler or C runtime participates. QEMU runs
the rebuilding programs and the rebuilt tools. The final scalar products
are checked as bytes in this experiment. Neither a general-purpose
self-hosted verifier nor a general backend correctness proof follows
from a fixed point over this corpus.
