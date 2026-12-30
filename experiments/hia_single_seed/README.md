# Reproduce the installed assembler using itself

Starting from the complete static `hia-all` ELF, [rebuild.sh](rebuild.sh)
regenerates the ten link inputs and every native helper before producing
another full assembler. This tests a different starting point than the
[split-emitter build](../hia_all_pipeline). The older `emit` file is not
supplied. Only after all three stages does the last installation also
recover that file and check the raw emitter bytes separately.

Use Linux x86-64, 4 KiB pages and a private executable work directory.
Bash, GNU coreutils, diffutils and util-linux provide process supervision,
checking and framing. No executable compiler, linker, library or reference
helper from an earlier generation is needed besides the installed
assembler. Keep the initial executable and supplied input tree trusted.

~~~sh
set -euo pipefail
D="$TREE/experiments/hia_single_seed"
W=$(mktemp -d)
bash "$D/rebuild.sh" "$ASSEMBLER" "$PREPARED" "$W/run"
cmp "$ASSEMBLER" "$W/run/g3/hia-all"
~~~

PREPARED holds the 13 HIA sources in [the manifest](sources.sha256).
The top level of an existing [full build](../hia_all_pipeline) or the
standalone distribution's src directory supplies these. The script copies
only those sources into a new directory. Source preparation, including
assembly of the authoring profile, is outside this test. The supplied
kernel sources are already HIA assembly.

At each stage the previous assembler emits eight flat kernels, the
prefix splitter, object packer, static linker kernel and filter. The
filter packages the linker. The packer builds the startup object and
nine kernel objects. The new HIA linker writes the single executable.
All [24 products](products.sha256) matched at each generation. The g3
directory was also compared with the split-emitter reference using
`diff -qr`. The resulting file is 2,641,920 bytes with SHA-256
`21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc`.

This is a fixed point for one host and these prepared inputs. It does
not establish a source-only cold start, semantic correctness of every
program or independence from the original seed's trust assumptions.
