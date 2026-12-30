#!/bin/bash
# Freeze the independently rebuilt single command, HIA source and smoke cases.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 ]] || { echo "usage: kit.sh BUILD ORIGINAL NEW_DIR" >&2; exit 64; }
here=$(dirname "$(realpath -e -- "$0")")
build=$(realpath -e -- "$1")
original=$(realpath -e -- "$2")
mkdir -m 700 -- "$3"
cd -- "$3"
name=hia-dispatch-linux-x86_64
mkdir -m 700 "$name" "$name/src"
cd "$name"
install -m 500 "$build/hia-dispatch" "$here/frame.sh" .
install -m 600 "$build/rebuild.bundle" "$original/example.hepta" "$here/USAGE.md" .
while read -r hash file; do
    [[ $hash =~ ^[0-9a-f]{64}$ && $file =~ ^src/[a-z0-9.-]+\.hepta$ ]] || exit 1
    install -m 600 "$build/$file" src/
done < "$here/sources.sha256"
sha256sum --strict --quiet -c "$here/sources.sha256"
sha256sum --strict --quiet -c - <<'SUM'
157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e  hia-dispatch
7047904c6a9949b602e5376f0bc515f2175e8161ee7ac2d48017ec2499f2c3ca  rebuild.bundle
b3b99632b4244c764df57bc9894662caaea91e72ba77ddd170de5c22d937e84e  example.hepta
SUM
./frame.sh src | cmp - rebuild.bundle
./hia-dispatch < rebuild.bundle | cmp - hia-dispatch
./hia-dispatch < example.hepta > example.o
{ printf HBW1; cat example.hepta; } | ./hia-dispatch > example-wide.o
sha256sum --strict --quiet -c - <<'SUM'
56ca81d5f67ecc527f273746704316b4d068f1dd008306bf19f9f40eed98354a  example.o
4a20d23354a5141b113b4cd8237aede47f70256b6605112278af6f6602b086e8  example-wide.o
SUM
sha256sum USAGE.md hia-dispatch frame.sh rebuild.bundle src/*.hepta example.hepta example.o example-wide.o > SHA256SUMS
sha256sum --strict --quiet -c SHA256SUMS
cd ..
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner --format=gnu -cf - "$name" |
    xz -6 --threads=1 --check=crc64 > "$name.tar.xz"
sha256sum "$name.tar.xz"
