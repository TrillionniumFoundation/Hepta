#!/bin/bash
# Assemble the complete HIA module before compiling it with the shared-call compiler.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 2 ]]; then
    echo 'Usage: bash rebuild.sh SHARED_BUILD NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$2"
cp -- "$1"/{candidate,shared.hepta,selfhost.hepta} "$here"/{author.hepta,input.sha256,limits.hia.inc} "$here"/0*.hia.inc "$2/"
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
pin input.sha256 14670f492a556187226d4cf0273ebb99a2ace2d49934cac576df466aac50c639
sha256sum --check --strict --status input.sha256
author=9c43a1c90acf67d0892e1e3713d3b229bb2d074a3902da95a79794941e2532a2
direct=fe2a1129b0334ed084eec210c46f0af8204d586deb499277add5803c8d576b23
chmod 500 candidate
emit ./candidate author.hepta author "$author"
chmod 500 author
cat shared.hepta 0*.hia.inc > request
emit ./author request body.inc 6d64f6cc3f32010306305b0a3d3e0ea2e4d8e486e26aa01fd07021e281590bc2
cat body.inc limits.hia.inc > blocks.hepta
pin blocks.hepta 299719ff3642fa3ecc0f403458dfaf190a533ef878fe29cc525ebc7fcc0d54ec
emit ./candidate blocks.hepta blocks "$direct"
chmod 500 blocks
emit ./blocks blocks.hepta successor "$direct"
chmod 500 successor
emit ./successor blocks.hepta third "$direct"
cmp blocks successor
cmp blocks third
emit ./successor author.hepta reauthor "$author"
emit ./successor shared.hepta recovered 985c475ae14676f75d1083a8b85ab1fe44a62e40deb700f47ad543e7d4c11bc6
cmp candidate recovered
emit ./successor selfhost.hepta B3.flat b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
sha256sum --check --strict --status input.sha256
sha256sum author blocks successor third recovered B3.flat
