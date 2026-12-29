#!/bin/bash
# Native record specialization for the single checked v4 fixture.
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -sm) != 'Linux x86_64' ]]; then
    echo 'Usage on Linux x86-64: bash grouped.sh FRAMES_COMPILER NEW_DIRECTORY' >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
tool=$(realpath -- "$1")
mkdir -m 700 -- "$2"
cd -P -- "$2"
cp -- "$tool" compiler
cp -- "$here/grouped.v4.fixture" fixture
{
    cat "$here/grouped.hia.inc"
    sed -n '/^fn find(/,/^# Record only/{ /^# Record only/!p; }' "$here/inline.hepta"
    sed -n '/^fn equal(/,$p' "$here/inline.hepta"
} >grouped.hepta
matches() {
    local sum
    sum=$(sha256sum <"$1")
    [[ "${sum%% *}" == "$2" ]] || { echo "digest mismatch for $1" >&2; exit 65; }
}
matches compiler 358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db
matches fixture 27e5a109f5a39ba9a95be9dc59211fb3cba68de84a53ed59c1123322dcac65d9
matches grouped.hepta 020840c75ebfa6c1ec665db1e0597d9cf4a49073ec49130c094a55165aa7e5f8
chmod 500 compiler
for kind in elaborate composite; do
    { printf '%s\n' "$kind"; cat fixture; } >"$kind.in"
    rc=0
    env -i PATH= ./compiler <"$kind.in" >"$kind.out" || rc=$?
    [[ $rc == 2 && ! -s $kind.out ]]
done
env -i PATH= ./compiler <grouped.hepta >editor
matches editor 90eab1e11d641871e0648eb808df563f9adaa2f6cfd83be7f83abfc50cf556d6
chmod 500 editor
env -i PATH= ./editor <fixture >core
matches core 2671940746ca08460ff71b50b498769d560b56682d6661fea242a4a372a5bf98
env -i PATH= ./compiler <core >object
matches object fc2fd600141a3b4e88f26c9bf0cdd5a1f2ad1930ddf338dff41a505cd162fb69
sha256sum compiler fixture grouped.hepta editor core object >products.sha256
sha256sum --check --strict --quiet products.sha256
cat products.sha256
