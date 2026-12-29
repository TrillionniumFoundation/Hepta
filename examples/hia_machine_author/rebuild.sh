#!/bin/sh
# Linux x86-64. A pinned native assembler, a copied author kit and HIA text.
set -eu
umask 077
PATH=/usr/bin:/bin
LC_ALL=C
export PATH LC_ALL
if [ "$#" -ne 3 ]; then
    echo "Usage: sh rebuild.sh ASSEMBLER_BIN AUTHOR_KIT NEW_DIRECTORY" >&2
    exit 64
fi

pin() {
    snapshot=$(sha256sum < "$1")
    if [ "${snapshot%% *}" != "$2" ]; then
        echo "Unexpected digest for $1" >&2
        exit 1
    fi
}

run() {
    timeout -k 2 30 env -i PATH= "$1" < "$2" > "$3"
}

compose() {
    { printf '%s' "$1"; cat "$2"; } > request
    run ./author request "$3"
}

here=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd)
mkdir -m 700 -- "$3"
dest=$(CDPATH='' cd -P -- "$3" && pwd)
mkdir -m 700 "$dest/bin"
for file in hia-as parse flat exec; do
    cp -- "$1/$file" "$dest/bin/"
done
cp -- "$2/compiler" "$2/inputs/hia_bootstrap/core_json_frontend.hepta" \
    "$2/inputs/hia_bootstrap/scalar_leaf_native.hepta" "$2/inputs/hia_renderer_author/renderer_entry.hia.inc" "$dest/"
cp -- "$2/inputs/hia_renderer_author/compose.hepta" "$dest/renderer_author.hepta"
cp -- "$here/input.sha256" "$here/compose.hepta" "$here/"*.hia.inc "$dest/"
cd "$dest"
sha256sum --check --strict --status input.sha256
chmod 500 bin/* compiler
bin/hia-as exec compose.hepta author
pin author ab80e10bc7d5e31a4934a9cf4e5aa8f77cb6168aef7f99a5293f33d0dd8ddf91

# Use seven shared helpers from the kit's v1 scalar leaf producer.
compose X scalar_leaf_native.hepta pair.inc
compose Y scalar_leaf_native.hepta words.inc
cat encoding.hia.inc pair.inc memory.hia.inc words.inc > readable.hepta
bin/hia-as flat readable.hepta readable.flat
pin readable.flat 3771c6f4674d24348bf135a631deadd49554cbca755d11d0a052f2585246ad20

# Recreate the renderer, then parse the numbered v2 assembly to Core and
# render its canonical v1 spelling. Check both source and image identities.
bin/hia-as exec renderer_author.hepta composer
pin composer 3af3f08390d48b17bfc407d6a530757d7eee4279eba96ad897f31431b102c756
cat renderer_entry.hia.inc core_json_frontend.hepta > request
run ./composer request renderer.hepta
pin renderer.hepta 53ad69161318e508b2333947b459e1d7b3ce7675a2593e42c0f506a778fbb89e
compose R renderer.hepta renderer.inc
cat render.hia.inc renderer.inc > render.hepta
bin/hia-as exec render.hepta render
pin render 8135b46fca57b0c5b5cec28cf2e5e25dae5fd4070621e524c34ced7df9ac7b05
compose N readable.hepta numbered.hepta
run ./bin/parse numbered.hepta core.json
run ./render core.json machine_encoding.hepta
pin machine_encoding.hepta 77e8894d68889a79d1dd97b6e5f6f5b1fe712871bfcc4618dc7f4e8632e88b90
run ./compiler machine_encoding.hepta machine_encoding.flat
cmp readable.flat machine_encoding.flat
bin/hia-as flat machine_encoding.hepta via_core.flat
cmp machine_encoding.flat via_core.flat

# Expose the private single-instruction packet interface as a test command.
compose R machine_encoding.hepta encoder.inc
cat command.hia.inc encoder.inc > command.hepta
bin/hia-as exec command.hepta encode
pin encode 015d9dc98397f3b34a459679ce83eb29d6a2cc1da0aab5a723958642a9ef88aa
run ./compiler command.hepta replay.elf
cmp encode replay.elf
sha256sum --check --strict --status input.sha256
sha256sum readable.hepta machine_encoding.hepta machine_encoding.flat encode
