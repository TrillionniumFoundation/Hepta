#!/bin/bash
# Build the explicit borrowed-entry candidate.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 2 ]]; then
    echo 'Usage: bash rebuild.sh TUPLE_BUILD NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$2"
cp -- "$1"/{tuples,tuples.hepta,selfhost.hepta} "$here"/{author.hepta,input.sha256,admission.hia.inc,emit.hia.inc} "$here"/edits.hia.inc "$2/"
cd -- "$2"
pin() {
    local sum
    sum=$(sha256sum < "$1")
    [[ ${sum%% *} == "$2" ]] || { echo "unexpected $1" >&2; exit 1; }
}
emit() {
    timeout -k 2 30 env -i PATH= "$1" < "$2" > "$3" 2> diagnostic
    [[ ! -s diagnostic ]]
    pin "$3" "$4"
}
pin input.sha256 3abd78d1d277fc464c576bd52c7ed77c409090d2c7d24206d04c5baece31b4a8
sha256sum --check --strict --status input.sha256
author=d73f613456d0e8d98a89a167f91a3934372996230f5fa3d0556099b109fcbfe7
image=a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb
chmod 500 tuples
emit ./tuples author.hepta author "$author"
chmod 500 author
cat tuples.hepta edits.hia.inc > request
emit ./author request body.inc 7efae197877e11351bbd5136dc2a82997405eb8430509e76eb691a7fc5ccb3c8
cat body.inc admission.hia.inc emit.hia.inc > borrowed.hepta
pin borrowed.hepta 1a00c47abc4b952c9eaae959ef9e5b9833458d30db26f1ea82a34ec54df24715
emit ./tuples borrowed.hepta borrowed "$image"
chmod 500 borrowed
emit ./borrowed borrowed.hepta successor "$image"
chmod 500 successor
emit ./successor borrowed.hepta third "$image"
cmp borrowed successor
cmp borrowed third
emit ./successor author.hepta reauthor "$author"
emit ./successor tuples.hepta recovered f5f2049d94439e6f6a6d60358bd9b1fce4195705a3b58df893fa839b450e2ece
cmp tuples recovered
emit ./successor selfhost.hepta B3.flat b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
sha256sum --check --strict --status input.sha256
sha256sum author borrowed successor third recovered B3.flat
