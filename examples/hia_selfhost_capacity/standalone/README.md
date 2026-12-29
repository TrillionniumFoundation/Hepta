# Standalone HIA source bootstrap for Linux x86-64

These are the complete HIA sources for the two [wide-argument
compilers](../wparams/README.md). They are both 951-function HIA
programs. No prebuilt Hepta executable or earlier stage directory is
needed. The [older staged build](../../../experiments/hia_agent_audit/TEXT_CHAIN.md)
followed by the return and argument extensions remains a separate way
to reproduce the bytes. This is an experimental build profile.

## Build and check

Start at the Hepta checkout root. Use Linux x86-64 with Bash, GNU
userland, mawk, and a temporary directory on an executable filesystem.

```bash
set -euo pipefail
D="$PWD/examples/hia_selfhost_capacity/standalone"
T=$(mktemp -d)
env -i /bin/bash "$D/build.sh" "$PWD" "$T/build" >"$T/build.log"
cmp "$D/build.log" "$T/build.log"
env -i /bin/bash "$D/core.sh" "$T/build" "$T/core" >"$T/core.log"
cmp "$D/core.log" "$T/core.log"
```

The resulting tools are `$T/build/second/compiler` and
`$T/build/second/wide`. The optional Core reproduction writes
`$T/core/reader` and both compact Core JSON representations. Use the wide
tool to rebuild these large sources. The following command reproduces the first product.

```bash
env -i PATH= "$T/build/second/wide" <"$T/build/compiler.hepta" >"$T/again"
cmp "$T/again" "$T/build/second/compiler"
```

## What is actually rebuilt

1. [The bootstrap assembler](bootstrap.hepta) is a 126-function HIA
   program. Its input convention is raw v1 text. An interpreter
   generated with the retained [numbered subset translator](../../../experiments/hia_a64_awk/lower.awk)
   and [word machine](../../../experiments/hia_a64_awk/machine.awk)
   runs this HIA source with its own 468,087 bytes as input. The script
   selects unframed input and a 16 MiB work buffer. The measured
   637,709,471 interpreted steps fit the explicit 780,000,000-step
   budget. The result is a 628,752-byte executable.
2. This executable assembles its own source, byte for byte, then
   assembles both complete backends. Fourteen source fragments are
   shared. The startup routine is supplied by [ordinary](src/ordinary.hia.inc)
   or [wide](src/wide.hia.inc). The [input manifest](input.sha256)
   and final source hashes disallow silent changes of either ordering
   or contents. The new wide backend then assembles both backends again.
3. The 126-function source selects the small startup when submitted
   directly to the general purpose tool. Twelve startup bytes differ
   from the large profile. The [HIA entry](driver.hia.inc) supplies
   the 16 MiB work buffer explicitly. The rebuilt wide tool assembles
   that driver with the bootstrap body. The driver reconstructs the
   **original seed bytes**. This final comparison uses identical
   startup parameters. The bare small-profile product is not counted
   as an identical seed.
4. [Core reproduction](core.sh) uses the seed to assemble the HIA
   [reader](src/assembly.hia.inc) already present in the complete
   compiler. It generates compact ordered Core JSON directly from each source.
   Two successive generations of wide tools assemble those Core
   inputs to the exact same two executables.

| Source | HIA bytes | Core bytes | Executable bytes |
| --- | ---: | ---: | ---: |
| Ordinary | 3,322,586 | 8,139,282 | 4,221,311 |
| Wide | 3,322,672 | 8,139,466 | 4,221,322 |

The reader preserves its own field order. A hosted verifier that
serializes objects with sorted keys gives different bytes. The
[Core log](core.log) records reader output. Its ordinary SHA-256 starts
with `8ae091d9`, while the hosted sorted form starts with `6b3a455c`.
The corresponding wide digests start with `a9cea43f` and `2bc0619f`.
Use the same serialization when comparing digests.

## Boundaries

The [source log](build.log) and [Core log](core.log) bind the seed,
driver, reader and fixed points. The [static review](SHORT_SEMANTICS.md)
checks the bootstrap against its earlier source, regenerates the AWK
instructions from typed Core independently and tests selected arithmetic
and memory formulas. Budget charging and the recursive output fallback
have different behavior outside the successful run. The general
assembler accepts inputs well beyond the default public validation
budgets. Reproducible output does not establish that every admitted
program is correct.

The OS, hardware, shell, file operations, mawk and its adapter,
the pinned sources and the expected hashes remain trusted. The
build neither runs the corpus applications nor installs services.
It makes no device, whole-language safety or performance guarantee.
