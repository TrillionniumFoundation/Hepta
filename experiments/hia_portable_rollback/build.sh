#!/bin/bash
# Add the optional rollback emitter alongside the byte-for-byte original.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 4 ]] || exit 64
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
base=$(realpath -e -- "$1")
seed=$(realpath -e -- "$2")
old=$(realpath -e -- "$3")
bash "$old/build.sh" "$base" "$seed" "$4"
cd -- "$4"
cp -- "$here/transaction.patch" .
sha256sum --check --strict --quiet <<'PINS'
e9bfe1b985db9f40c0bcd1052756b86b198311d5b1d04a96332f4840e43d7dd4  transaction.patch
970bac6d169a5ed513771d2d0907cc725c9fa6ffb9a1687ebccc4a0c68aea11c  hia-mutable
PINS
patch --batch --fuzz=0 --silent -o transaction.hepta.inc mutable.hepta.inc < transaction.patch
{ cat transaction.hepta.inc; sed '1d; 2s/fn f0(/fn f76(/' core.hepta; } > transaction.hepta
sha256sum --check --strict --quiet <<'PINS'
20739649fe7091613e45e9bd06b43cac9a8d295af039954acd4c37ec2d0603c8  transaction.hepta.inc
3082ff247ba8a1634cfea487384089655ae7927192f68fe3f3dbeaa9ac8ce9e7  transaction.hepta
PINS
timeout 90 env -i PATH='' ./hia-all < transaction.hepta > transaction
sha256sum --check --strict --quiet <<'PINS'
f9cf66d24f34cfb0c19b48fb45a696501d9050f40dcce7911398b04a3aed9e81  transaction
PINS
sed -e 's/363c426a73ce2b5dcb71de9a38c12b3826c110afc4b6cc3985bd67a9845c05bc  mutable/f9cf66d24f34cfb0c19b48fb45a696501d9050f40dcce7911398b04a3aed9e81  transaction/' \
    -e 's@/mutable >@/transaction >@' \
    -e 's/"termination_proof":false/"write_visibility":"on-success","max_frame_bytes":66704,"termination_proof":false/' \
    hia-mutable > hia-rollback
chmod 500 hia-rollback transaction
