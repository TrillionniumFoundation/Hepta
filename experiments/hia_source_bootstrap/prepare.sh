#!/bin/bash
# Reconstruct HIABLD02 from tracked text without a previous HIA command.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 2 ]] || exit 64
ROOT=$(realpath -e -- "$1")
W=$(realpath -m -- "$2")
E="$ROOT/experiments"
B="$ROOT/examples/hia_bootstrap"
mkdir -m 700 -- "$W"
bash "$E/hia_x64_cold_suite/materialize.sh" "$ROOT" "$W/text"
cd -- "$W"
mkdir src
for f in shared frontend gate admit version render render-flat; do
    sed '1s/ selfhost_exec$/ pipeline_native/' "text/$f.hepta" > "src/$f.flat.hepta"
done
patch --batch --quiet --fuzz=0 src/shared.flat.hepta < "$E/hia_block36/shared.patch"
cp "$E/hia_whitespace/normalize.flat.hepta" src/
cp "$E/hia_native_pipeline/prefix.hepta" src/
cp "$E/hia_enum_native/lower.hepta" src/enum.hepta
cp "$E/hia_complete_nominal/lower.hepta" src/lower.hepta
cp "$E/hia_inprocess_build/pack.hepta" src/legacy.hepta
cp "$E/hia_dispatch_791/pack.hepta" src/
cp "$B/elf_static_linker.hepta" src/linker.hepta
patch --batch --quiet --fuzz=0 -o text/fp.hepta "$B/selfhost.hepta" < "$E/hia_fp64_words/research.patch"
sed '1s/ selfhost_exec$/ pipeline_native/' text/fp.hepta > src/fp64.hepta
{
    sed '1s/ selfhost_exec$/ pipeline_native/' "$E/hia_wide_scalar/wide.prefix.hepta.inc"
    sed -e '1d' -e '2s/^fn f0(/fn f76(/' "$B/core_admission.hepta"
} > src/wide.hepta
sha256sum --quiet --strict --check "$E/hia_dispatch_791/sources.sha256"
bash "$E/hia_dispatch_791/frame.sh" src > rebuild.bundle
echo '7047904c6a9949b602e5376f0bc515f2175e8161ee7ac2d48017ec2499f2c3ca  rebuild.bundle' | sha256sum -c -
