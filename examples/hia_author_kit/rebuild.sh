#!/bin/sh
# Native development kit. No Python, host assembler, linker or reference targets.
set -eu
umask 077
LC_ALL=C
PATH=/usr/bin:/bin
export PATH LC_ALL
if [ "$#" -ne 3 ]; then
    echo "Usage: sh rebuild.sh COMPILER BOOTSTRAP_SOURCE_DIRECTORY NEW_DIRECTORY" >&2
    exit 64
fi

pin() {
    line=$(sha256sum < "$1")
    if [ "${line%% *}" != "$2" ]; then
        echo "Unexpected digest for $1" >&2
        exit 1
    fi
}

run() {
    timeout -k 2 20 env -i PATH= "$1" < "$2" > "$3"
}

stage() {
    for file in "$@"; do
        cp -- "$here/../$file" "$dest/$file"
    done
}

frame_record() {
    { printf L; cat "$1"; } > request
    run "$record" request "$2"
}

member() {
    { printf 'M%s\n' "$1"; cat "$2"; } > request
    run ./framer request entry
    printf '%s\n' "$1" >> "$3.names"
    cat entry >> "$3.records"
}

finish() {
    { printf H; cat "$1.names"; } > request
    run ./framer request header
    cat header "$1.records" > "$2"
}

here=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd)
mkdir -m 700 -- "$3"
dest=$(CDPATH='' cd -P -- "$3" && pwd)
mkdir -m 700 "$dest/source" "$dest/image" "$dest/kit"
cp -- "$1" "$dest/seed"
cp -- "$here/framer.hepta" "$dest/source/framer.hepta"
cp -- "$here/input.sha256" "$dest/"
cp -- "$here/replay.sh" "$dest/kit/"
donors='selfhost source_build_policy source_build_packer source_build_bootstrap
core_json_frontend scalar_leaf_native selfhost_keyword_bundle_packer keyword_frame'
for role in $donors; do
    cp -- "$2/$role.hepta" "$dest/source/"
done
for scope in hia_function_author hia_keyword_author hia_renderer_author; do
    mkdir -m 700 "$dest/$scope"
    stage "$scope/rebuild.sh"
done
stage hia_function_author/input.sha256 hia_function_author/assemble.hepta \
    hia_function_author/keyword.hia.inc hia_function_author/immediate.hia.inc \
    hia_function_author/exec8.hia.inc hia_function_author/exec9.hia.inc \
    hia_keyword_author/input.sha256 hia_keyword_author/author.hepta \
    hia_keyword_author/format.hia.inc hia_keyword_author/keywords.txt \
    hia_renderer_author/compose.hepta hia_renderer_author/renderer_entry.hia.inc
cd "$dest"
sha256sum --check --strict --status input.sha256
pin seed 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
chmod 500 seed

# Reconstruct all five generated sources. Both existing replays remain mandatory.
/bin/sh hia_renderer_author/rebuild.sh ./seed source/core_json_frontend.hepta renderer
/bin/sh hia_keyword_author/rebuild.sh ./seed source keyword
cp renderer/replay/assembly_renderer.hepta source/
cp keyword/replay.hepta source/selfhost_keyword_table.hepta
for role in selfhost_keyword_core scalar_leaf_immediates_native keyword_packer_cli; do
    cp "keyword/build/replay/$role.hepta" source/
done
cp hia_keyword_author/author.hepta source/keyword_author.hepta
cp hia_renderer_author/compose.hepta source/renderer_author.hepta
cp hia_function_author/assemble.hepta source/function_author.hepta

# Reproduce the original three-role builder and exact six-member source kit.
record=./keyword/build/replay/record
compiler=./keyword/build/replay/classic.elf
other=./keyword/build/replay/keyword.elf
cmp ./seed "$compiler"
chmod 500 "$compiler"
{ printf P; cat source/source_build_packer.hepta; } > request
run "$record" request packer.hepta
run "$compiler" packer.hepta packer
pin packer 2ece81f1711f1c30c631e4ce25650ebe5cc94e086890237ebd8706e294428624
chmod 500 packer
for role in source_build_policy selfhost source_build_packer; do
    run "$compiler" "source/$role.hepta" "$role.flat"
    frame_record "source/$role.hepta" "$role.source"
    frame_record "$role.flat" "$role.image"
done
pin selfhost.flat b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
{ printf S; cat source_build_policy.source selfhost.source source_build_packer.source; } > request
run "$record" request bootstrap.sources
pin bootstrap.sources f9098329da8898855d994213bc226bb97033cf9c1f875c2793805157a36f7729
{ printf F; cat source_build_policy.image selfhost.image source_build_packer.image; } > request
run "$record" request bootstrap.frame
pin bootstrap.frame eed801ec41f81269d4c5cd0947bf8a28cb798ed60fc473707c055a2e179710a9
run ./packer bootstrap.frame builder
pin builder 66a21421954541ebb16582ea24b36e67fcd0942173c177d7216a0a970c540cf1
chmod 500 builder
timeout -k 2 120 env -i PATH= ./builder build < bootstrap.sources > kit/sourcekit.bin
pin kit/sourcekit.bin 1f30858f2246faa0b379277af6c64c1bd8c3c41498322f3237221dcec4bc43ac
timeout -k 2 120 env -i PATH= ./builder pack < kit/sourcekit.bin > kit/hia-source-build
cmp builder kit/hia-source-build
chmod 500 kit/hia-source-build
timeout -k 2 120 env -i PATH= ./kit/hia-source-build build < bootstrap.sources > successor.kit
cmp kit/sourcekit.bin successor.kit
timeout -k 2 120 env -i PATH= ./kit/hia-source-build pack < successor.kit > successor
cmp builder successor

# Compile with the repacked builder. Independently reproduce each image using
# the new keyword compiler. Both paths must produce the same complete stream.
run "$compiler" source/framer.hepta framer
pin framer 90e6e4b72d9fd57d9493a84c799b1c5e4e028e6c8cf451e38ccf0d941b9c7f12
chmod 500 framer
for role in source_build_policy selfhost source_build_packer source_build_bootstrap \
        core_json_frontend scalar_leaf_native selfhost_keyword_bundle_packer keyword_frame \
        renderer_author function_author keyword_author framer assembly_renderer \
        selfhost_keyword_table selfhost_keyword_core scalar_leaf_immediates_native \
        keyword_packer_cli; do
    name=$role.hepta
    run "$other" "source/$name" "image/$name.bin"
    member "$name" "source/$name" sources
    member "$name" "source/$name" expected
    member "$name.bin" "image/$name.bin" expected
done
finish sources kit/sources.hiarel
finish expected expected.hiarel
timeout -k 2 120 env -i PATH= ./kit/hia-source-build build < kit/sources.hiarel > kit/paired.hiarel
cmp expected.hiarel kit/paired.hiarel
cmp selfhost.flat image/selfhost.hepta.bin
cmp renderer/replay/assembly_renderer.flat image/assembly_renderer.hepta.bin
cmp keyword/replay.flat image/selfhost_keyword_table.hepta.bin
cmp keyword/build/replay/semantic.flat image/selfhost_keyword_core.hepta.bin
cmp keyword/build/replay/immediate.flat image/scalar_leaf_immediates_native.hepta.bin
cmp keyword/build/replay/pack image/keyword_packer_cli.hepta.bin
sha256sum --check --strict --status input.sha256
pin kit/sources.hiarel e80284cf3ecf07f967da08e4a59a0be021506aac74051331747e6deff9714c2d
pin kit/paired.hiarel 15e843ec9d8decc4c8c6f0b2ea1beb2ecdb6e983d7726ebfb9fb1fc0b8969caa

# Preserve the author inputs separately from the built targets. A copied kit
# can regenerate everything using the classic compiler recreated by HIA.
mkdir -m 700 kit/inputs kit/inputs/hia_bootstrap kit/inputs/hia_author_kit
for role in $donors; do
    cp "source/$role.hepta" kit/inputs/hia_bootstrap/
done
cp -R hia_function_author hia_keyword_author hia_renderer_author kit/inputs/
cp input.sha256 source/framer.hepta kit/replay.sh "$here/rebuild.sh" kit/inputs/hia_author_kit/
cp "$compiler" kit/compiler
pin kit/compiler 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
cd kit
chmod 400 sourcekit.bin sources.hiarel paired.hiarel
sha256sum compiler hia-source-build sourcekit.bin sources.hiarel paired.hiarel replay.sh \
    inputs/hia_bootstrap/* inputs/hia_author_kit/* inputs/hia_function_author/* \
    inputs/hia_keyword_author/* inputs/hia_renderer_author/* > SHA256SUMS
cat SHA256SUMS
