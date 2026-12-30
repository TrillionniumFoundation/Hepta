#!/bin/bash
# Package the scratch-built HIA image and the four tools it produces.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 ]] || exit 64
EXP=$(realpath -e -- "$1/experiments")
SOURCE=$(realpath -e -- "$2")
mkdir -m 700 -- "$3"
cd -- "$3"
mkdir -m 700 hia-linux-x86_64
cd hia-linux-x86_64
install -m 500 "$SOURCE/hia-dispatch" hia
install -m 500 "$EXP/hia_dispatch_791/frame.sh" frame.sh
install -m 600 "$SOURCE/rebuild.bundle" .
mkdir src
for f in "$SOURCE/src/"*.hepta; do install -m 600 "$f" src/; done
sha256sum --quiet --strict --check "$EXP/hia_dispatch_791/sources.sha256"
echo '157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e  hia' | sha256sum -c -
./frame.sh src | cmp - rebuild.bundle
./hia <rebuild.bundle | cmp - hia
install -m 600 "$EXP/hia_line_endings/u32.hepta" example.hepta
install -m 600 "$EXP/hia_register_x64/saturate.reg" .
while read -r name program check; do
    install -m 600 "$EXP/$program.hepta" "$name.hepta"
    ./hia <"$name.hepta" >"$name"
    echo "$check  $name" | sha256sum --check --strict --quiet
    chmod 500 "$name"
done <<'BIN'
hia-reg-x64 hia_register_x64/assemble 35184be981f40b2e82d543fea90045cfcaec00928233817bf3504af07cbf7040
hia-check-x64 hia_checked_register/check 5da8f3ba469cc3e9d0cb2d29795a207b1e561a92cf830b2a98cc73e6fa92c955
hia-reg-arm64 hia_register_arm64/assemble f59de527ae018eab37ac774c3a8851e090775f83168b581616f5247f38d9a764
hia-check-arm64 hia_checked_register_arm64/check 662850c71fe81983ea50286b0c3238ba8181bc71dcc933db9c0f2dbc5a412e9f
BIN
for isa in x64 arm64; do
    "./hia-reg-$isa" <saturate.reg >"saturate-$isa.o"
    { printf 'HIAREG01 2 flow_saturate\n'; cat "saturate-$isa.o"; } |
        "./hia-check-$isa" >"saturate-$isa.receipt"
    tail -c +65 "saturate-$isa.receipt" | cmp - "saturate-$isa.o"
done
sha256sum hia hia-* src/* frame.sh rebuild.bundle example.hepta saturate* >SHA256SUMS
sha256sum --strict --quiet -c SHA256SUMS
cd ..
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner --format=gnu -cf - hia-linux-x86_64 |
    xz -6 --threads=1 --check=crc64 >hia-linux-x86_64.tar.xz
wc -c hia-linux-x86_64.tar.xz
echo '29b887e3acf9be4af327d50177e7465ebdb1bd8004c161be856333540c821ae0  hia-linux-x86_64/SHA256SUMS' | sha256sum -c -
sha256sum hia-linux-x86_64.tar.xz
