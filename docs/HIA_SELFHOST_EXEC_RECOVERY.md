# Recovering the HIA assembler from its own source

On Linux x86-64, run the focused exercise from the repository root with a
working GNU ld and a temporary directory that allows execution.

```sh
python3 -B -m unittest -v tests.test_hia_selfhost_exec_roundtrip
```

The exercise builds a fresh seed from the complete
[assembler source](../examples/hia_bootstrap/selfhost.hepta). Python verifies
and emits the seed, then GNU ld links it. The seed consumes the same HIA source
with the output module set to `selfhost_exec` and emits E1, a static ELF.
Every subsequent translation uses the actual predecessor ELF with an empty
PATH. The Python harness supplies source bytes, supervises each process,
checks exit and cleanup records, and compares every output byte.

| Input to the predecessor | Executions | Required result |
| --- | --- | --- |
| Original compiler source | E1 → E2 → E3 | All three executables match |
| Change the emitted wrapper frame from 64 to 80 bytes | E3 → M1 → M2 → M3 | M1 differs from M2. M2 and M3 match and differ from E1. |
| Invalid source | M3 | Exit 2 with empty stdout |
| Original compiler source restored | M3 → R1 → R2 → R3 | R1 differs from R2. R2 and R3 exactly reproduce E1. |

The one-generation delay matters. The running compiler emits the new
compiler's outer wrapper. Its replacement first changes the outer wrapper of
the following generation. Recovery starts with M3 and source bytes, with no
saved executable supplied as a fallback.

## Making room in the assembler

The test explicitly composes two existing source edits before building the
seed. It [threads empty decisions](HIA_AUTHORING_CFG_V1.md) and then
[shares identical return tails](../tools/hia_authoring_return_tails.py)
within each function. It reassembles the rendered candidate and checks that
the entire Core document survived the round trip.

For the original assembler at commit
`e8e4620c38ddad64a57a8fc54aed027fb85b82b7`, the measured sizes were

| Quantity | Original | Threading only | Both edits | Profile limit |
| --- | ---: | ---: | ---: | ---: |
| Functions | 126 | 126 | 126 | 128 |
| Blocks | 1,520 | 1,425 | 1,315 | 1,536 |
| Operations | 8,057 | 8,057 | 7,883 | 8,192 |
| Assembly bytes, flat profile | 468,872 | 456,475 | 444,835 | 1,048,576 |
| Flat compiler bytes | 628,108 | Unmeasured | 588,770 | 1,048,576 |
| Static ELF bytes | 628,650 | Unmeasured | 589,312 | 1,048,576 |

E3 builds the compact source into C1. C1 compiles it to C2, which compiles
it to C3. All three ELF images must match, and C3 must emit the original E1
when given the original executable-profile source. E3 and C3 must also
emit identical bytes on each of four inputs, including the original and
compact flat-profile sources, the bytesum sample and the identity filter.

The measured ELF reduction is 39,338 bytes (6.26%). Only two function slots
remain. The result measures size. It does not establish lower latency or
equivalence for every input. Compiler defaults and fixed limits stay unchanged.

## A separate assembly program

The [identity filter](../examples/hia_bootstrap/stdio_identity.hepta) uses
the executable profile's fixed three-buffer entry. The kernel adapter reads
stdin into a read-only input view and supplies distinct mutable output and
scratch views. The function copies exactly the input length to output and
returns that length as a u32. The adapter admits at most 1 MiB, so this
conversion is exact for every accepted input.

E3, M3, R3 and C3 each build both flat machine code and a static executable for
this program. Flat wrapper reservations must change from 64 to 80 bytes and
back. The executable must reproduce empty input, three binary bytes including
NUL and 0xff, and a full 1 MiB block. One extra input byte must cause exit 3
with empty stdout. The test runs all these cases through separate processes
and discards its temporary images on exit.

The exercise concerns the bounded [fixed Core](HIA_SELF_HOSTING_CORE.md).
Source recovery here means regenerating identical compiler bytes. It does
not authorize a service deployment or replace the original 180-second
source-only cold qualification, the modular M0–M3 chain or the paired
Runtime checks. The fixed point alone gives no proof of compiler correctness.
