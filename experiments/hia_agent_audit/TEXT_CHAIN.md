# One run from a text seed to the complete frozen product manifest

On Linux x86-64 the driver copies 949 pinned text inputs (611 HIA files,
113 fragments and 225 support files). It clears the executable bits,
verifies every copied byte, and repeats the checks after the last step.
The four auxiliary files beside the driver have independent digest pins.
The [input list](inputs-586.sha256) is for the checkout at
[586d7e1](https://github.com/TrillionniumFoundation/Hepta/tree/586d7e1678220e7e73c0de4fb0be21a01cb29757).
Use the driver from this revision and supply that checkout as SOURCE_ROOT.

```bash
set -euo pipefail
D="$PWD/experiments/hia_agent_audit"
W=$(mktemp -d)
env -i /bin/bash "$D/text_chain.sh" "$SOURCE_ROOT" "$W/run" >"$W/out.log"
cmp "$D/text-chain.log" "$W/out.log"
cmp "$D/chain.sha256" "$W/run/chain.sha256"
(cd "$W/run" && sha256sum --check --quiet chain.sha256)
```

The seed interpreter executes the compiler expressed in HIA. It takes
632,173,697 steps and writes a 628,650-byte executable. Three subsequent
native builds from the same source each produce the same bytes. That
seed drives 35 ordered stages. Both final FRAMES compilers are rebuilt
through their HIA and canonical Core paths. The resulting ordinary
compiler is passed directly to the [corpus replay](DIRECT_586.md).
It reproduces all 620 planned products with 613 distinct digests and
83,880,707 aggregate bytes. The plan includes multiple output forms
and explicit commands. All 49 corresponding unprefixed refusals also
match. Replay measures products, without running those 620 outputs.

The [transcript](text-chain.log) and [digest list](chain.sha256)
are from a single Xeon run, 91 min 29.951 s elapsed under concurrent
load. A prior trial made input copies read-only and stopped when a
bootstrap stage updated a private copy. This driver leaves private
input copies writable, then compares their complete paths and contents
to the starting manifest. These checks concern the final state.
The output compiler, seed log and replay log also matched the separate
runs byte for byte.

This closes a specific reproducibility question. No previously built
Hepta binary, Python verifier, LLVM or Rust compiler is supplied to
this invocation. The trusted base still includes Linux, x86-64,
Bash, mawk, GNU userland, the scripts, their inputs and the expected
hashes. See the [seed procedure](SEED_X64.md). Reaching a fixed point
does not prove preservation of program meaning, eliminate reliance
on host tools, or bootstrap every runtime service and ISA.
