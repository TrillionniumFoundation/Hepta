#!/bin/bash
# Rebuild the existing unmodified core-admission image and its native command.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 ]]; then
    echo 'Usage: bash rebuild.sh MULTI_BUILD FROZEN_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$3"
cp -- "$1"/{borrowed,tuples} "$2"/examples/hia_bootstrap/{core_admission,core_admission_cli_packer}.hepta "$3/"
cp -- "$here/author.hepta" "$here/../multi/input.sha256" "$here/sources.sha256" "$3/"
cd -- "$3"
pin() {
    local digest
    digest=$(sha256sum < "$1")
    [[ "$2" == "${digest%% *}" ]] || { echo "Unexpected $1" >&2; exit 1; }
}
emit() {
    timeout -k 2 30 env -i PATH= "$1" < "$2" > "$cc.out/$3" 2> diagnostic
    [[ ! -s diagnostic ]]
    if [[ $# == 4 ]]; then pin "$cc.out/$3" "$4"; fi
}
pin input.sha256 5681cdb00ec31f498bc32f1f59f638f4b1639ff43af9af5419739f9d6a3ffe8d
pin sources.sha256 547e450d54d86f87d0bed60fee4c95ee5c1c592936b964a28f7628e797f47cd3
sha256sum --strict --check --status sources.sha256
for cc in tuples borrowed; do
    pin "$cc" "$(awk -v cc="$cc" '$2==cc{print $1}' input.sha256)"
    chmod 500 "$cc"
    mkdir "$cc.out"
    emit "./$cc" author.hepta author
    emit "./$cc" core_admission.hepta kernel f4141e33a2d7016cbe839b712999924b01b4784e8701b716592a5ff0e6a780ea
    emit "./$cc" core_admission_cli_packer.hepta flat 63444ce0d4c400ff35243718e44995c2fdeaacf814344dad78503e14d6dc7383
done
cmp tuples.out/author borrowed.out/author
for cc in tuples borrowed; do
    chmod 500 "$cc.out/author"
    emit "./$cc.out/author" core_admission_cli_packer.hepta command.hepta d8602e278ce1a9224abb4042d3083d73503c1e8123dcb3f69d7aa0467f129f36
    emit "./$cc" "$cc.out/command.hepta" command c1433ca5f0a3407a5f204ec38aa504c5a8f20f779cb0209b8455d877d930da39
    chmod 500 "$cc.out/command"
    emit "./$cc.out/author" "$cc.out/kernel" frame
    { printf 'HIACV001\134\341\007\0\0\0\0\0'; cat "$cc.out/kernel"; } | cmp - "$cc.out/frame"
    emit "./$cc.out/command" "$cc.out/frame" verify 1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b
done
for file in author kernel flat command.hepta command frame verify; do
    cmp "tuples.out/$file" "borrowed.out/$file"
done
cp borrowed.out/verify hia-verify-core
chmod 500 hia-verify-core
sha256sum hia-verify-core borrowed.out/{author,frame}
