#!/bin/sh
# Explicit Linux x86-64 experiment. The original encoder stays installed.
set -eu
umask 077
PATH=/usr/bin:/bin
LC_ALL=C
export PATH LC_ALL
if [ "$#" -ne 3 ]; then
    echo "Usage: sh rebuild.sh MACHINE_AUTHOR_BUILD AUTHOR_KIT NEW_DIRECTORY" >&2
    exit 64
fi

run() {
    timeout -k 2 30 env -i PATH= "$1" < "$2" > "$3"
}

body() {
    { printf R; cat "$1"; } > request
    run ./author request "$2"
}

here=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd)
mkdir -m 700 -- "$3"
dest=$(CDPATH='' cd -P -- "$3" && pwd)
cp -- "$1/author" "$1/machine_encoding.hepta" "$1/machine_encoding.flat" "$1/encode" "$dest/"
cp -- "$2/compiler" "$2/inputs/hia_function_author/assemble.hepta" "$dest/"
cp -- "$here/"*.hia.inc "$here/input.sha256" "$here/output.sha256" "$dest/"
cd "$dest"
sha256sum --check --strict --status input.sha256
chmod 500 compiler author
run ./compiler assemble.hepta assemble
sha256sum --check --strict --status <<'PIN'
6c6974222a8446c56917f54b012777dd59a63b46658d5096c53195c4ee9efe26  assemble
PIN
chmod 500 assemble
body machine_encoding.hepta encoder.inc
cat v9.hia.inc encoder.inc > control.hepta
cat v9.hia.inc word.hia.inc control.hepta > request
run ./assemble request word.hepta
cat v9.hia.inc inline.hia.inc word.hia.inc control.hepta > request
run ./assemble request inline.hepta

for variant in control word inline; do
    run ./compiler "$variant.hepta" "$variant.flat"
    body "$variant.hepta" "$variant.inc"
    cat command.hia.inc "$variant.inc" > "$variant.command.hepta"
    run ./compiler "$variant.command.hepta" "$variant.elf"
    cat measure.hia.inc "$variant.inc" > "$variant.loop.hepta"
    run ./compiler "$variant.loop.hepta" "$variant.loop.flat"
done
cmp machine_encoding.flat control.flat
cmp encode control.elf
sha256sum --check --strict --status input.sha256
sha256sum --check --strict --status output.sha256
chmod 500 control.elf word.elf inline.elf
sha256sum control.flat word.flat inline.flat
