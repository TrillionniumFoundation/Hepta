# Rebuild every native command from one copy of the new HIA emitter

Starting with the 674,002-byte Linux x86-64 [emitter](../hia_x64_additional),
one private build produced three identical generations of all nine installed
native executables. A clean rerun with the same sources produced the same
result. Two Bash entry scripts and two check manifests are copied unchanged
at each step. [The complete digest list](products.sha256) distinguishes all
13 files, including the four support files.

## Reproduce

Use a trusted private executable directory, Bash, GNU coreutils, diff,
sed and patch. The experiment needs the reviewed HIA seed named below.
Use a pristine [source tree](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9)
for ROOT and run the scripts from this directory. EMIT points to
the emit file from the extended assembler installation.

~~~sh
set -eu
umask 077
W=$(mktemp -d)
bash materialize.sh "$ROOT" "$W/src"
bash rebuild.sh "$W/src" "$EMIT" "$W/result"
"$W/result/g3/hia-x64" --describe
"$W/result/g3/hia-json-core" exports 8 increment < "$ROOT/examples/hia_program/counter.hepta" > "$W/increment.o"
~~~

[Source preparation](materialize.sh) assembles ten pinned HIA inputs
from source files and patches. The [source list](sources.sha256) is
checked again before the rebuild. The four support files live in
src/support. [Rebuilding](rebuild.sh) can be run separately with that
directory and one executable. Its SHA-256 must be
`e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77`.
The old 763df38 seed, shim and preinstalled CLI are absent from the
rebuild inputs. A failed build can leave a partial private directory.
Use only a run that exits successfully.

## How the generations relate

1. The starting emitter builds shared.hepta into generation one's emit.
   Each following generation starts from its immediate predecessor.
2. The new emitter builds two temporary emitters and the installed
   version and render-flat programs. The first temporary emitter uses
   two alternate packed constants in its HIA source to preserve the
   original 3 MiB startup mapping and 1 MiB scratch for normalize,
   frontend, gate, admit and render. The second makes the dedicated
   4 MiB [Core admission tool](../hia_core_admit_wide) from the same
   admit source. No previously emitted image is patched.
3. The script checks the seed and each generated tool before its first
   use. It compares the entire installed tree between generations, then
   invokes the final CLI on shared.hepta and compares every output byte
   with its own emit executable.

The tool executables receive source bytes through stdin with an empty
PATH. No Python, LLVM, system assembler or external linker participates
in this build. This result covers the nine native commands, excluding
the Bash scripts, the host OS, independent verification, composite
orchestration, the MCP server and cross-platform tools. Reproducibility
from a trusted seed is not an independent proof of seed correctness.
