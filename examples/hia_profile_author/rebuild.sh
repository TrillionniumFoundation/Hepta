#!/bin/sh
# Reuse the reviewed author kit and three donor assemblies on Linux x86-64.
set -eu
umask 077
PATH=/usr/bin:/bin
LC_ALL=C
export PATH LC_ALL
if [ "$#" -ne 3 ]; then
    echo "Usage: sh rebuild.sh AUTHOR_KIT BOOTSTRAP_SOURCE_DIRECTORY NEW_DIRECTORY" >&2
    exit 64
fi

pin() {
    sum=$(sha256sum < "$1")
    if [ "${sum%% *}" != "$2" ]; then
        echo "Unexpected digest for $1" >&2
        exit 1
    fi
}

run() {
    timeout -k 2 20 env -i PATH= "$1" < "$2" > "$3"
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
cp -- "$1/compiler" "$1/hia-source-build" "$1/sourcekit.bin" \
    "$1/inputs/hia_function_author/assemble.hepta" "$1/inputs/hia_author_kit/framer.hepta" "$dest/"
for name in borrowed_module_frontend borrowed_module_linker native_filter_packer; do
    cp -- "$2/$name.hepta" "$dest/"
done
cp -- "$here/"*.hia.inc "$here/specialize.hepta" "$here/profiles.txt" \
    "$here/input.sha256" "$here/output.sha256" "$dest/"
cd "$dest"
sha256sum --check --strict --status input.sha256
chmod 500 compiler hia-source-build
timeout -k 2 120 env -i PATH= ./hia-source-build pack < sourcekit.bin > successor
cmp hia-source-build successor
chmod 500 successor
run ./compiler assemble.hepta assemble
run ./compiler framer.hepta framer
run ./compiler specialize.hepta specialize
pin assemble 6c6974222a8446c56917f54b012777dd59a63b46658d5096c53195c4ee9efe26
pin framer 90e6e4b72d9fd57d9493a84c799b1c5e4e028e6c8cf451e38ccf0d941b9c7f12
pin specialize 2fee8116ccde4691963677f98db953f57424d6e2fb0d773cec131c85d8f0fb4a
chmod 500 assemble framer specialize

mkdir -m 700 stage source image
while read -r profile target donor; do
    case "$profile" in
        L2|L3) cat "$target.hia.inc" f20.hia.inc "$donor.hepta" > request ;;
        F2|F3|P1|P2|P3|P4) cat "$target.hia.inc" "$donor.hepta" > request ;;
        *) exit 2 ;;
    esac
    run ./assemble request "stage/$profile"
    { printf '%s' "$profile"; cat "stage/$profile"; } > request
    name=$target.hepta
    run ./specialize request "source/$name"
    run ./compiler "source/$name" "image/$target.flat"
    member "$name" "source/$name" sources
    member "$name" "source/$name" expected
    member "$name.bin" "image/$target.flat" expected
done < profiles.txt
sha256sum --check --strict --status output.sha256
finish sources sources.hiarel
finish expected expected.hiarel
timeout -k 2 120 env -i PATH= ./successor build < sources.hiarel > paired.hiarel
cmp paired.hiarel expected.hiarel
sha256sum --check --strict --status input.sha256
sha256sum --check --strict --status output.sha256
sha256sum sources.hiarel paired.hiarel
