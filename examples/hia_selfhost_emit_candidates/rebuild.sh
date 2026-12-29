#!/bin/sh
# Parallel experiments, never a selector for an installed compiler.
set -eu
umask 077
LC_ALL=C
PATH=/usr/bin:/bin
export PATH LC_ALL
if [ "$#" -ne 2 ]; then
    echo 'Usage: sh rebuild.sh AUTHOR_KIT NEW_DIRECTORY' >&2
    exit 64
fi

run() {
    timeout -k 2 30 env -i PATH= "$1" < "$2" > "$3"
}

author() {
    variant=$1
    shift
    printf 'hia-asm.v1 hepta.hia.program.v9 selfhost\n' | cat - "$@" selfhost.hepta > request
    run ./assemble request "$variant.hepta"
    printf 'hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n' | cat - "$variant.hepta" > request
    run ./assemble request "$variant.exec.hepta"
    run ./compiler "$variant.hepta" "$variant.flat"
    run ./compiler "$variant.exec.hepta" "$variant.elf"
}

here=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd)
mkdir -m 700 -- "$2"
dest=$(CDPATH='' cd -P -- "$2" && pwd)
cp -- "$1/compiler" "$1/inputs/hia_function_author/assemble.hepta" \
      "$1/inputs/hia_bootstrap/selfhost.hepta" "$here/"*.hia.inc \
      "$here/input.sha256" "$here/output.sha256" "$dest/"
cd "$dest"
sha256sum --check --strict --status input.sha256
chmod 500 compiler
run ./compiler assemble.hepta assemble
sha256sum --check --strict --status <<'PIN'
6c6974222a8446c56917f54b012777dd59a63b46658d5096c53195c4ee9efe26  assemble
PIN
chmod 500 assemble
author control
author emit write4.hia.inc emit.hia.inc
author state write4.hia.inc state.hia.inc emit.hia.inc
sha256sum --check --strict --status output.sha256
cmp selfhost.hepta control.hepta
cmp compiler control.elf
for variant in control emit state; do
    chmod 500 "$variant.elf"
    run "./$variant.elf" "$variant.exec.hepta" "$variant.successor"
    cmp "$variant.elf" "$variant.successor"
    chmod 500 "$variant.successor"
    run "./$variant.successor" "$variant.hepta" "$variant.rebuilt"
    cmp "$variant.flat" "$variant.rebuilt"
    run "./$variant.successor" control.hepta "$variant.rollback"
    cmp control.flat "$variant.rollback"
done
sha256sum --check --strict --status input.sha256
sha256sum --check --strict --status output.sha256
sha256sum control.flat emit.flat state.flat
