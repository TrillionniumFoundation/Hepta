#!/bin/bash
# Replay all three disjoint, preselected JSON corpora. Never execute final outputs.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 5 ]]; then
    echo 'Usage: bash all.sh PRIMITIVE_BUILD HISTORICAL_BUILD MULTI_BUILD FROZEN_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$4")
mkdir -m 700 -- "$5"
out=$(realpath -e -- "$5")
(
    cd -- "$here/.."
    sha256sum --check --strict --status <<'PINS'
05a0677116b4ecd37db432c35bdff94a7e4a6401dbb711d744c8ce934ca896a4  primitive/replay.sh
edc35c6ec39da0c2ca8add84715034798b05edd5f163bf4a137b4d2379c395ba  historical/replay.sh
db551fbf19cfd61f37de98d1c7d7268acaae63b74b6d47642dc35ce58a658907  multi/replay.sh
PINS
)
bash "$here/../primitive/replay.sh" "$1" "$root" "$out/primitive"
bash "$here/../historical/replay.sh" "$2" "$root" "$out/historical"
bash "$here/replay.sh" "$3" "$root" "$out/multi"
(
    cd -- "$out"
    cut -d' ' -f1 {primitive,historical,multi}/plans.list | sort > paths
    [[ $(wc -l < paths) == 56 && $(uniq paths | wc -l) == 56 ]]
    sha256sum {primitive,historical}/*.product multi/*.o > products.sha256
    [[ $(wc -l < products.sha256) == 56 ]]
    sha256sum --check --strict --status <<'PINS'
a4ef2a158156939194ebbdebd24058a32e7cc02fb5563fab383295fa42e7f428  paths
ab599d5286a41ca16c902e4724177ba547337b24acf5d74cbd643a8b6dcd4386  products.sha256
PINS
    sha256sum paths products.sha256
)
