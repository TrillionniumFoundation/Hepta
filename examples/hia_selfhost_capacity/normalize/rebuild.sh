#!/bin/bash
# Build the explicit private tuple candidate.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 2 ]]; then
    echo 'Usage: bash rebuild.sh LEGACY_BUILD NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$2"
cp -- "$1"/{legacy,legacy.hepta,selfhost.hepta} "$here"/{author.hepta,input.sha256,tuples.hia.inc} "$here"/edits.hia.inc "$2/"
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
pin input.sha256 ea30f4adbf6de8b4ed5d8b4a7063f51b35a7112d739571454ef9fed74fe019c1
sha256sum --check --strict --status input.sha256
author=e55031c06f7ae8fd00110a86adf642f7beae6604f3bda3f4ea82b9479fff7622
image=f5f2049d94439e6f6a6d60358bd9b1fce4195705a3b58df893fa839b450e2ece
chmod 500 legacy
emit ./legacy author.hepta author "$author"
chmod 500 author
cat legacy.hepta edits.hia.inc > request
emit ./author request body.inc 4335db826f37bb35dd830b0d3f8814644adf1f67d16e1094c7d4cfcfe7e1fc6c
cat body.inc tuples.hia.inc > tuples.hepta
pin tuples.hepta 49eb80463ae50b284a7da21207dbf2b030018f8532f2f6f63923a6abebd84e8c
emit ./legacy tuples.hepta tuples "$image"
chmod 500 tuples
emit ./tuples tuples.hepta successor "$image"
chmod 500 successor
emit ./successor tuples.hepta third "$image"
cmp tuples successor
cmp tuples third
emit ./successor author.hepta reauthor "$author"
emit ./successor legacy.hepta recovered a81d0766e4f47f09f5378ae19208d21871a9da70e61c0ea18a45add2644a3caa
cmp legacy recovered
emit ./successor selfhost.hepta B3.flat b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
sha256sum --check --strict --status input.sha256
sha256sum author tuples successor third recovered B3.flat
