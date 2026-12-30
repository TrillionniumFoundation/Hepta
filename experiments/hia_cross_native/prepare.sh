#!/bin/bash
# Prepare an offline source set. Run only on a trusted checkout.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 2 ]] || exit 64
D=$(cd -- "$(dirname -- "$0")" && pwd -P)
H=$(realpath -e -- "$1")
B="$H/examples/hia_bootstrap"
E="$H/experiments"
mkdir -m 700 -- "$2"
cd -- "$2"
mkdir src experiments
cp "$D"/{pack,route}.hepta src/
sed '1s/ native_filter_packer$/ selfhost_exec/' "$B/native_filter_packer.hepta" >src/filter.hepta
sed '1s/ assembly_core_frontend$/ pipeline_native/' "$B/assembly_core_frontend.hepta" >src/frontend.hepta
cp "$B/elf_static_linker.hepta" src/link.hepta
for p in flow buffer mutable rollback; do
    cp -rH "$E/hia_portable_$p" experiments/
    patch -p1 --batch --silent --fuzz=0 < "$E/hia_flow_short_names/$p.patch"
    dir=experiments/hia_portable_$p
    inc="$dir/$p.hepta.inc"
    core="$p.core"
    if [[ $p == rollback ]]; then
        inc=rollback.inc
        core=mutable.core
        patch --batch --fuzz=0 --silent -o "$inc" experiments/hia_portable_mutable/mutable.hepta.inc < "$dir/transaction.patch"
    else
        patch --batch --fuzz=0 --silent -o "$core" "$B/core_admission.hepta" < "$dir/offset.patch"
    fi
    { cat "$inc"; sed '1d; 2s/fn f0(/fn f76(/' "$core"; } |
        sed '1s/ selfhost_exec$/ pipeline_native/' > "src/$p.hepta"
done
M="$E/hia_win64_mutable"
patch --batch --silent --fuzz=0 -o wback.inc "$M/mutable.hepta.inc" < "$M/transaction.patch"
for p in wmut wback; do
    inc="$M/mutable.hepta.inc"
    if [[ $p == wback ]]; then inc=wback.inc; fi
    { cat "$inc"; sed '1d; 2s/fn f0(/fn f76(/' "$B/core_admission.hepta"; } |
        sed '1s/ selfhost_exec$/ pipeline_native/' > "src/$p.hepta"
done
while read -r role path; do
    sed '1s/ selfhost_exec$/ pipeline_native/' "$E/hia_$path" > "src/$role.hepta"
done <<'TABLE'
win win64_source/assemble.hepta
wbuf win64_buffer/assemble.hepta
wreg win64_coff/assemble.hepta
xreg register_x64/assemble.hepta
areg register_arm64/assemble.hepta
xcheck checked_register/check.hepta
acheck checked_register_arm64/check.hepta
guide native_help/help.hepta
TABLE
(cd src; sha256sum --check --strict --quiet "$D/source.sha256")
