#!/bin/bash
# Assemble the standalone tools twice, then use the new assembler for its own inputs.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 ]]; then
    echo "Usage: rebuild.sh COMPILER BOOTSTRAP_DIRECTORY NEW_DIRECTORY" >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
mkdir -m 700 -- "$3"
dest=$(cd -P -- "$3" && pwd)
mkdir "$dest/input"
cp -- "$1" "$dest/seed"
cp -- "$here"/{hia-as,cli_frame.hepta,adjust.hepta,input.sha256} "$dest/input/"
cp -- "$here"/../hia_function_author/{assemble.hepta,exec8.hia.inc,exec9.hia.inc} "$dest/input/"
for name in selfhost assembly_core_frontend core_json_frontend core_json_cli_packer native_filter_packer source_build_bootstrap; do
    cp -- "$2/$name.hepta" "$dest/input/"
done
cd "$dest"
(cd input && sha256sum --check --strict --status input.sha256)
sha256sum --check --strict --status <<'PIN'
763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60  seed
PIN
chmod 500 seed
run() {
    timeout -k 2 30 env -i PATH= "$1" < "$2" > "$3"
}
for phase in first second; do
    mkdir "$phase" "$phase/tool"
    cd "$phase"
    build() {
        if [[ $phase == first ]]; then
            run ../seed "$2" "$3"
        else
            ../first/tool/hia-as "$1" "$2" "$3"
        fi
        if [[ $1 == exec ]]; then chmod 500 "$3"; fi
    }
    build exec ../input/assemble.hepta compose
    build exec ../input/source_build_bootstrap.hepta length
    build exec ../input/cli_frame.hepta frame
    for name in native_filter_packer core_json_cli_packer selfhost; do
        version=8
        if [[ $name == selfhost ]]; then version=9; fi
        cat "../input/exec$version.hia.inc" "../input/$name.hepta" > request
        run ./compose request "$name.hepta"
        build exec "$name.hepta" "$name.exec"
    done
    cmp ../seed selfhost.exec
    for name in selfhost assembly_core_frontend core_json_frontend; do
        build flat "../input/$name.hepta" "$name.flat"
        if [[ $name != selfhost ]]; then
            { printf L; cat "$name.flat"; } > request
            run ./length request "$name.record"
        fi
    done
    { printf HIAFLT01; cat assembly_core_frontend.record; } > request
    run ./native_filter_packer.exec request tool/parse
    for mode in flat elf exec; do
        case $mode in
            flat) tag=0 ;;
            elf) tag=1 ;;
            exec) tag=2 ;;
        esac
        { printf '%b' "\\0$tag"; cat core_json_frontend.record selfhost.flat; } > request
        run ./frame request packed
        run ./core_json_cli_packer.exec packed "tool/$mode"
    done
    cp ../input/hia-as tool/
    chmod 500 tool/*
    # Each invocation rechecks the actual private copies before running them.
    tool/hia-as flat ../input/selfhost.hepta compiler.bin
    cmp selfhost.flat compiler.bin
    tool/hia-as exec selfhost.hepta compiler
    cmp ../seed compiler
    tool/hia-as elf ../input/adjust.hepta adjust.o
    sha256sum compose length frame *.exec *.flat tool/* adjust.o compiler.bin compiler > files.sha256
    cd ..
done
cmp first/files.sha256 second/files.sha256
for file in first/tool/*; do cmp "$file" "second/tool/${file##*/}"; done
sha256sum --check --strict --status <<'PIN'
b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96  second/compiler.bin
PIN
cp -r -- second/tool bin
echo "Rebuilt and compared both stages. Run $dest/bin/hia-as"
