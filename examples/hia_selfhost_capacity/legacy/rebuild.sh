#!/bin/bash
# Read v6 and v7 without promoting the source schema.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 2 ]]; then
    echo 'Usage: bash rebuild.sh EXPORT_BUILD NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$2"
cp -- "$1"/{exports,exports.hepta,selfhost.hepta} "$here"/{author.hepta,input.sha256,schema.hia.inc} "$here"/0*.hia.inc "$2/"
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
pin input.sha256 b2d043256fab0df38ff68caa9560e476708357897887962b509395fe7930f50a
sha256sum --check --strict --status input.sha256
author=7541c7fe7b866fc711670a58151ab3bb30586bc02a28c31b989d838798347960
image=a81d0766e4f47f09f5378ae19208d21871a9da70e61c0ea18a45add2644a3caa
chmod 500 exports
emit ./exports author.hepta author "$author"
chmod 500 author
cat exports.hepta 0*.hia.inc > request
emit ./author request body.inc f1bc9b166c729cd73ded36f5e6d8271386a803735ed6ffd0f810254cb5ec1ec0
cat body.inc schema.hia.inc > legacy.hepta
pin legacy.hepta 4e66b780a57fa19db25609f04877ae7020a6e9cb47d1283754943402c4678986
emit ./exports legacy.hepta legacy "$image"
chmod 500 legacy
emit ./legacy legacy.hepta successor "$image"
chmod 500 successor
emit ./successor legacy.hepta third "$image"
cmp legacy successor
cmp legacy third
emit ./successor author.hepta reauthor "$author"
emit ./successor exports.hepta recovered bab5af193ece2920751fc218a53bf71419ac7dc0c0b797fb1a89c372dfb7b825
cmp exports recovered
emit ./successor selfhost.hepta B3.flat b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
sha256sum --check --strict --status input.sha256
sha256sum author legacy successor third recovered B3.flat
