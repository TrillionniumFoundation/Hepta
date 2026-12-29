# Checking HIA source before the raw ARM64 build

The [raw compiler](CHECKED_CLI.md) reads a compact, bounded profile.
An HIA pass now runs the existing selfhost compiler checks on the named
source and repeats them on the final numbered source. The next stage
takes its input directly from the successful pass. The raw ARM64 compiler
and earlier experiments remain unchanged.

The [HIA change](admit_cli.diff) selects the standalone entry and
modifies the final return path of f0. All parser, type-checker and
machine-emission functions retain their previous code. The pass still
runs the x86-64 emission work internally, even on the ARM64 host.
After a nonempty result that fits the output buffer it checks that
the input fits as well. It overwrites the output prefix with the input
and returns the original length. A compiler error or capacity refusal
publishes no bytes through the CLI. Private temporary output space may
have been used.

## Reproduction

Use the Linux x86-64 environment from [CHECKED_CLI.md](CHECKED_CLI.md),
including QEMU AArch64 Linux user mode 10.2.1. NEW is the retained
output of that build. Choose a fresh executable directory GATED.
For the independent comparison use isolated Python 3.12, Z3 4.15.4,
ROOT at `a3b05d17d91020620cb13b0b07c62a414d56752e` and no Hepta
selection variables.

```sh
bash "$WORD/admit_cli.sh" "$NEW" "$GATED" >admit_cli.log
cmp admit_cli.log "$WORD/admit_cli.log"
cmp "$GATED/products.sha256" "$WORD/admit_cli.products.sha256"
cmp "$GATED/receipts.txt" "$WORD/admit_cli.receipts.txt"
python3 -IB "$WORD/prove_admit.py" --hepta "$ROOT" --admitted "$GATED" >prove_admit.json
cmp prove_admit.json "$WORD/prove_admit.json"
```

The [shell replay](admit_cli.sh) uses both earlier HIA compilers to
build the new HIA pass for both architectures. Each host must produce
the same bytes as the other for a given target. The pass then checks
its own source and the ARM64 compiler source, which each reproduce
their initial images.

| Output | SHA-256 |
| --- | --- |
| AArch64 pass | `356262b5fb0a34e369771350aee1681987035871c30fbab52653a046abd0db4d` |
| x86-64 pass | `384e4110672cc48d4a94b178523f964d61208278b05acf79387b3ac6bc3bb738` |

## From author text to executable

For each application the HIA v2 normalizer supplies compact v1. The
pass returns the named source, the [symbol pass](SYMBOLS.md) numbers
it, and the indenter supplies the second input. The admission pass
returns those final bytes unchanged. Only this returned source goes
to the ARM64 application emitter. The replay requires the x86-64
compiler to produce identical images from both accepted forms.
It also requires the two ARM64-targeting compilers to agree on the
complete image. The original three applications must match their
previously recorded executables.

The [104 observations](admit_cli.receipts.txt) include eight rejected
sources per host. Six of those still resolve through the symbol table.
The pass must reject all six again after numbering. The other two
have a duplicate definition or an unresolved function name, which
the symbol pass independently refuses. A final recovery run must
reproduce the original gray image. The [log](admit_cli.log) binds the
[retained files](admit_cli.products.sha256).

A fourth application deliberately changes the red weight from 77 to
76. It passes both compiler checks. Its accepted sources and executable
identities must differ from the original. On one red pixel the outputs
are 77 and 76. This control distinguishes language validity from
agreement with a particular specification. Only the separately pinned
control image is run for the alternate result.

## Independent checks and limits

[The comparison](prove_admit.py) checks the pinned input digests,
all 130 retained files and the original and numbered Core fields. It reconstructs complete
AArch64 ELFs for the admission pass, checked compiler and four
applications using the existing independent Core encoder, raw caller
description and ELF layout. One pinned in-memory extension adds the
checked narrowing guard to the comparison encoder. The checker requires
all bytes of each image and both actual runtime text observations for
that subject to match. It starts no image. The recorded 2,299-byte
[result](prove_admit.json) has SHA-256
`b6c3fe8d8a08c60f0ea95ba559ba7a2ef561853d00ac212412656ad44c3a486a`.

Z3 checks the changed f0 blocks with independent input and output
buffers, unsigned 64-bit sizes up to 1 MiB and an arbitrary value
from the original final compiler-length read. The loop starts at
offset zero. Each iteration accesses an in-range byte, preserves the
copied prefix and advances by one. The returned length and every
returned byte must match the source. Omitting a store admits a
counterexample. These implications begin at the original success
path and assume the earlier compiler checks.

Separate checks interpret both verified f2 functions over the full
RGB8 domain. They rule out intermediate overflow, zero division
and disagreement with the respective integer formulas. The red
pixel is a satisfying witness for the difference. These checks
cover this edit and these fixtures. They give no general proof of
the entire compiler, ABI, machine-code execution or untrusted input.
Linux AArch64 runs here are emulated. There is no deployment or
device observation.
