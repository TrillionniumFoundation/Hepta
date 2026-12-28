#!/bin/bash
# Rebuild two release owners from the native Agent, then verify a private transition.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 || $1 != /* || $2 != /* || $3 != /* ]]; then
    echo 'usage: bash release.sh /checkout /reviewed/exec/hia-native /new-directory' >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
src=$1/examples/hia_bootstrap
work=$3
bash "$here/rebuild.sh" "$1" "$2" "$work"
cd -- "$work/g3"
check_bytes() {
    local hash
    hash=$(sha256sum < "$1")
    [[ ${hash%% *} == "$2" ]] || { echo "Unexpected bytes in $1" >&2; exit 1; }
}
timeout 20 ./exec assemble < "$here/release_rebuild.hepta" > rframe
check_bytes rframe bc237e64a45a34be8eb7e44443f23fd5ca53cadf037ed8cc8d16c3a28a9af00e
chmod 700 rframe
{ printf I; cat "$src/release_install_packer.hepta"; } | timeout 20 ./rframe | timeout 20 ./exec assemble > ipack
{ printf S; cat "$src/release_selection_packer.hepta"; } | timeout 20 ./rframe | timeout 20 ./exec assemble > spack
check_bytes ipack 81f0123dfbbdc994189919dc4227dea396e9877bbe88863b2ac53f6331e416ff
check_bytes spack aaa5683906184fc7756ecee7759718ccb6497677017dd8d75bec0e021a96ebc8
chmod 700 ipack spack
for component in release_install_policy sha256_stream release_selection_policy; do
    { printf L; timeout 20 ./compiler < "$src/$component.hepta"; } | timeout 20 ./frame > "$component.record"
done
{ printf R; cat release_install_policy.record sha256_stream.record; } | timeout 20 ./rframe | timeout 20 ./ipack > hia-release
{ printf T; cat release_install_policy.record sha256_stream.record release_selection_policy.record; } |
    timeout 20 ./rframe | timeout 20 ./spack > hia-select
check_bytes hia-release 7e9308354b35debe06b440b4b2561d586c325c440c63c6dcfe1c6302a7cde7a9
check_bytes hia-select 109cd418eec4b992e010af885e1d81cf99db29b0c22087ee2434cc2696a60556
chmod 700 hia-release hia-select

root=$work/releases
mkdir -m 700 -- "$root"
a=dbfb99a30210a283456bc2ed0341335ecb714f466a8cc305a0abb33c8684d041
b=21bac95abf999f24c835d0a7a3263b6891a92c51d0766d9c6fe4da065ba20fcd
for profile in flat exec; do
    { printf B; cat "$profile"; } | timeout 20 ./rframe > "$profile.pack"
done
check_bytes flat.pack "$a"
check_bytes exec.pack "$b"
expect_exit() {
    local want=$1 code=0
    shift
    timeout 20 "$@" > refusal.stdout 2> refusal.stderr || code=$?
    [[ $code == "$want" && ! -s refusal.stdout ]] || { echo "Expected exit $want, got $code" >&2; exit 1; }
}
observe() {
    local seq=$1 pin=$2 profile=$3
    timeout 20 ./hia-select status "$root" > "status-$seq.json"
    timeout 20 ./hia-select verify "$root" "$seq" "$pin" < "$profile.pack" > "verified-$seq.json"
    cmp "$profile" "$root/$pin/hia-native"
    timeout 20 "$root/$pin/hia-native" capabilities > "capabilities-$seq.json"
    timeout 20 "./$profile" capabilities | cmp - "capabilities-$seq.json"
}
expect_exit 11 ./hia-release install "$root" "$b" < flat.pack
[[ ! -e "$root/$b" ]]
for profile in flat exec; do
    pin=$a
    if [[ $profile == exec ]]; then pin=$b; fi
    timeout 20 ./hia-release install "$root" "$pin" < "$profile.pack" > "installed-$profile.json"
    timeout 20 ./hia-release verify "$root" "$pin" < "$profile.pack" > "readback-$profile.json"
done
timeout 20 ./hia-select activate "$root" 0 - "$a" < flat.pack > activate-1.json
observe 1 "$a" flat
timeout 20 ./hia-select activate "$root" 1 "$a" "$b" < exec.pack > activate-2.json
observe 2 "$b" exec
expect_exit 19 ./hia-select activate "$root" 1 "$a" "$b" < exec.pack
expect_exit 11 ./hia-select rollback "$root" 2 "$b" "$a" < exec.pack
timeout 20 ./hia-select verify "$root" 2 "$b" < exec.pack | cmp - verified-2.json
timeout 20 ./hia-select rollback "$root" 2 "$b" "$a" < flat.pack > rollback-3.json
observe 3 "$a" flat
cmp capabilities-1.json capabilities-3.json
printf '%s\n' NATIVE_AGENT_PRIVATE_RELEASE_PASS
