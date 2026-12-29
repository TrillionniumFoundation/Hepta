#!/bin/sh
# Linux x86-64. Start with one explicitly pinned standalone HIA compiler.
set -eu
umask 077
PATH=/usr/bin:/bin
LC_ALL=C
export PATH LC_ALL
if [ "$#" -ne 3 ]; then
    echo "Usage: sh rebuild.sh COMPILER BOOTSTRAP_SOURCE_DIRECTORY NEW_DIRECTORY" >&2
    exit 64
fi

pin() {
    sum=$(sha256sum < "$1")
    if [ "${sum%% *}" != "$2" ]; then
        echo "Unexpected digest for $1" >&2
        exit 1
    fi
}

run_app() {
    timeout -k 2 20 env -i PATH= "$1" < "$2" > "$3"
}

compose() {
    cat "../$1.hia.inc" "$2" > request
    run_app ./assemble request "$3"
}

here=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd)
mkdir -m 700 -- "$3"
dest=$(CDPATH='' cd -P -- "$3" && pwd)
cp -- "$1" "$dest/seed"
for name in selfhost scalar_leaf_native selfhost_keyword_table selfhost_keyword_bundle_packer \
        source_build_bootstrap keyword_frame; do
    cp -- "$2/$name.hepta" "$dest/"
done
for name in assemble.hepta keyword.hia.inc immediate.hia.inc exec8.hia.inc exec9.hia.inc input.sha256; do
    cp -- "$here/$name" "$dest/"
done
cd "$dest"
sha256sum --check --strict --status input.sha256
pin seed 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
chmod 500 seed

compiler=../seed
for round in first replay; do
    mkdir -m 700 "$round"
    cd "$round"
    run_app "$compiler" ../assemble.hepta assemble
    pin assemble 6c6974222a8446c56917f54b012777dd59a63b46658d5096c53195c4ee9efe26
    chmod 500 assemble
    compose keyword ../selfhost.hepta selfhost_keyword_core.hepta
    compose immediate ../scalar_leaf_native.hepta scalar_leaf_immediates_native.hepta
    compose exec9 ../selfhost_keyword_bundle_packer.hepta keyword_packer_cli.hepta
    compose exec9 ../selfhost.hepta classic_exec.hepta
    compose exec8 scalar_leaf_immediates_native.hepta immediate_exec.hepta
    pin selfhost_keyword_core.hepta d11de980c66837a99f2fd8328b7ba4ad505c31d08f0cab6a035e9b79cfd9a942
    pin scalar_leaf_immediates_native.hepta 387f9b0926230dadfbfcbcce74dadb2f2483686e0b773964db4c2f113e91d2c3
    pin keyword_packer_cli.hepta f227c2a4554edcbcb8faef0ee561b02505b77802980d9495ddeabf1c5d1e980e
    pin classic_exec.hepta e05dea693c85c7e6f5a9ebbb40019bd908893520e28c1cfddbc299ed87ff153e
    pin immediate_exec.hepta 4878b964bb32d9bcc6ad1ab790f4ba737d65ff452978cc237e81bbae15832e5b

    run_app "$compiler" selfhost_keyword_core.hepta semantic.flat
    run_app "$compiler" scalar_leaf_immediates_native.hepta immediate.flat
    run_app "$compiler" keyword_packer_cli.hepta pack
    run_app "$compiler" classic_exec.hepta classic.elf
    run_app "$compiler" immediate_exec.hepta immediate.elf
    run_app "$compiler" ../selfhost_keyword_table.hepta table.flat
    run_app "$compiler" ../source_build_bootstrap.hepta record
    run_app "$compiler" ../keyword_frame.hepta frame
    pin semantic.flat f2ee688a8d7685ee00df15247775ab6db265e18530a98e234a6bc114f80e3003
    pin immediate.flat a0648e766ff27aa3a329e55f66e7da45e58f2c6a285cd63015db1862601ac766
    pin pack cdcb59a751794d829efaee4ebf054719dae1af0cc31fc605da28c0c006fb4570
    cmp ../seed classic.elf
    pin immediate.elf 221ad187ee244ff12d28c8738b5117f05cc24455e7f671de6f91c96b461f654f
    pin table.flat d8429f3de899b75772d6749dc2455171e99ceb7e14210546a42d6b34bc4827c0
    pin record c0a21b5083b9a9ee317d0e4a0a5e1b5a704aa423ecff920775b5cd2c14db0c38
    pin frame d0e7562e3a020de381f111460a600119fa9073efd9db479ff36197d70bab33bd
    chmod 500 record frame pack
    { printf L; cat table.flat; } > request
    run_app ./record request table.record
    { printf '\002'; cat table.record semantic.flat; } > request
    run_app ./frame request delivery.frame
    pin delivery.frame 30eb3957738fe435d8ca44b7b5e708c30312c833424acec344d9c81826f9d475
    run_app ./pack delivery.frame keyword.elf
    pin keyword.elf 5be2ba046505da2768a4d127be0ee089b965324ea4ed4674bb92ac1380215950
    chmod 500 keyword.elf
    cd ..
    compiler=../first/keyword.elf
done
for name in assemble selfhost_keyword_core.hepta scalar_leaf_immediates_native.hepta \
        keyword_packer_cli.hepta classic_exec.hepta immediate_exec.hepta semantic.flat \
        immediate.flat table.flat pack classic.elf immediate.elf record frame table.record \
        delivery.frame keyword.elf; do
    cmp "first/$name" "replay/$name"
done
sha256sum replay/keyword.elf replay/immediate.elf replay/classic.elf
