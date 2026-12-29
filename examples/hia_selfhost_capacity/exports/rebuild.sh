#!/bin/bash
# Build a separate command with an optional exports request line.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 2 ]]; then
    echo 'Usage: bash rebuild.sh BLOCK_BUILD NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$2"
cp -- "$1"/{blocks,blocks.hepta,selfhost.hepta} "$here"/{author.hepta,input.sha256,request.hia.inc} "$here"/0*.hia.inc "$2/"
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
pin input.sha256 907647d15e1b486759d66f50b52b4f215547aafe34a63ab3629abb964f455812
sha256sum --check --strict --status input.sha256
author=4164b8eda9b587f581f5e27b460db9fe6d0cb9203ec82e034c70a8c4a17546d3
image=bab5af193ece2920751fc218a53bf71419ac7dc0c0b797fb1a89c372dfb7b825
chmod 500 blocks
emit ./blocks author.hepta author "$author"
chmod 500 author
cat blocks.hepta 0*.hia.inc > request
emit ./author request body.inc 1e75f95e010e4f7a948aa83fc68e26c9e44ee64a577decbeb940f61cec1afb6b
cat body.inc request.hia.inc > exports.hepta
pin exports.hepta e39535ae99bdf46edefcd4aeeab52fbb560f08bed6599ffe0fad6a3380681c02
emit ./blocks exports.hepta exports "$image"
chmod 500 exports
emit ./exports exports.hepta successor "$image"
chmod 500 successor
emit ./successor exports.hepta third "$image"
cmp exports successor
cmp exports third
emit ./successor author.hepta reauthor "$author"
emit ./successor blocks.hepta recovered fe2a1129b0334ed084eec210c46f0af8204d586deb499277add5803c8d576b23
cmp blocks recovered
emit ./successor selfhost.hepta B3.flat b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
sha256sum --check --strict --status input.sha256
sha256sum author exports successor third recovered B3.flat
