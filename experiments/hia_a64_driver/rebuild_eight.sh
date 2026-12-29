#!/bin/bash
# Stage the source generators on a separate architecture, hash every assembled compiler.
set -eu
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 4 ]]; then echo 'Usage: bash replay_generators.sh QEMU DRIVER_STAGE3 FUSED NEW_FOLDER' >&2; exit 64; fi
qemu=$(realpath -e -- "$1")
arm=$(realpath -e -- "$2")
base=$(realpath -e -- "$3")
mkdir -- "$4"
dest=$(realpath -e -- "$4")
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$here/../..")
programs=$root/examples/hia_selfhost_capacity
boot=$root/examples/hia_bootstrap
wide=$root/experiments/hia_wide_direct
cd "$dest"

check() {
    actual=$(sha256sum <"$1")
    [[ ${actual%% *} == "$2" ]] || { echo "unexpected $1" >&2; exit 1; }
}
produce() {
    timeout -k 2 60 env -i PATH= "$qemu" "$arm" <"$1" >"$2"
    chmod 500 "$2"
}
generate() {
    timeout -k 2 60 env -i PATH= "$qemu" "./$1" <"$2" >"$3"
}
stage() {
    local name=$1 src=$2 image=$3
    check "$name.hepta" "$src"
    timeout -k 2 60 env -i PATH= "$base" <"$name.hepta" >"$name.x86"
    check "$name.x86" "$image"
    chmod 500 "$name.x86"
    timeout -k 2 60 env -i PATH= "./$name.x86" <"$name.hepta" >"$name.second"
    cmp "$name.x86" "$name.second"
    timeout -k 2 60 env -i PATH= "./$name.x86" <"$boot/selfhost.hepta" >"$name.B3"
    check "$name.B3" b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
    sha256sum "$name.gen" "$name.hepta" "$name.x86" "$name.second" "$name.B3"
    base=$dest/$name.x86
}
check "$qemu" 73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943
check "$arm" c12249539353ba935455b728b2e0155fff3e0acd2177cab8c71ad832e3faed95
check "$base" 9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59
produce "$programs/author.hepta" fused.gen
{ printf C; cat "$boot/selfhost.hepta"; } >layout.request
{ printf E; cat "$boot/assembly_v2_frontend.hepta"; } >frontend.request
generate fused.gen layout.request layout.inc
generate fused.gen frontend.request frontend.inc
cat "$programs/"{entry,expand}.hia.inc layout.inc frontend.inc >fused.hepta
stage fused 4afe529da08a0d67917c34cf05bba6afaec257c2a20f55ca3e37687565de2e01 9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59
produce "$programs/wide/restore.hepta" wide.gen
cat "$wide/bounded.hepta" "$boot/selfhost.hepta" >wide.input
generate wide.gen wide.input backend.inc
cat "$programs/wide/entry.hia.inc" "$programs/expand.hia.inc" backend.inc frontend.inc >wide.hepta
stage wide 8f5109b9d053b201ac62a9d44ee0096564b242d9d1cf4801a2ae054741fb760c 34c20c3745ac26b636b7bebbee3e528009af1b8a3736f6595298d5a7c2837c7c
produce "$programs/shared/author.hepta" shared.gen
cat backend.inc "$programs/shared/"{args,mode,type,root}.hia.inc >shared.input
generate shared.gen shared.input shared.inc
cat "$programs/wide/entry.hia.inc" "$programs/expand.hia.inc" shared.inc frontend.inc "$programs/shared/shared.hia.inc" >shared.hepta
stage shared 69235bf309cffbf8e4ca186132e5952c150ae3401ad226de4732d87904faa4ac 985c475ae14676f75d1083a8b85ab1fe44a62e40deb700f47ad543e7d4c11bc6
next_source() {
    local parent=$1 name=$2 piece=$3
    produce "$programs/$name/author.hepta" "$name.gen"
    cat "$parent.hepta" "$programs/$name/"0*.hia.inc >"$name.input"
    generate "$name.gen" "$name.input" "$name.body"
    cat "$name.body" "$programs/$name/$piece.hia.inc" >"$name.hepta"
}
next_source shared blocks limits
stage blocks 299719ff3642fa3ecc0f403458dfaf190a533ef878fe29cc525ebc7fcc0d54ec fe2a1129b0334ed084eec210c46f0af8204d586deb499277add5803c8d576b23
next_source blocks exports request
stage exports e39535ae99bdf46edefcd4aeeab52fbb560f08bed6599ffe0fad6a3380681c02 bab5af193ece2920751fc218a53bf71419ac7dc0c0b797fb1a89c372dfb7b825
next_source exports legacy schema
stage legacy 4e66b780a57fa19db25609f04877ae7020a6e9cb47d1283754943402c4678986 a81d0766e4f47f09f5378ae19208d21871a9da70e61c0ea18a45add2644a3caa
produce "$programs/normalize/author.hepta" tuples.gen
cat legacy.hepta "$programs/normalize/edits.hia.inc" >tuples.input
generate tuples.gen tuples.input tuples.body
check tuples.body 4335db826f37bb35dd830b0d3f8814644adf1f67d16e1094c7d4cfcfe7e1fc6c
cat tuples.body "$programs/normalize/tuples.hia.inc" >tuples.hepta
stage tuples 49eb80463ae50b284a7da21207dbf2b030018f8532f2f6f63923a6abebd84e8c f5f2049d94439e6f6a6d60358bd9b1fce4195705a3b58df893fa839b450e2ece
produce "$programs/borrowed/author.hepta" borrowed.gen
cat tuples.hepta "$programs/borrowed/edits.hia.inc" >borrowed.input
generate borrowed.gen borrowed.input borrowed.body
check borrowed.body 7efae197877e11351bbd5136dc2a82997405eb8430509e76eb691a7fc5ccb3c8
cat borrowed.body "$programs/borrowed/"{admission,emit}.hia.inc >borrowed.hepta
stage borrowed 1a00c47abc4b952c9eaae959ef9e5b9833458d30db26f1ea82a34ec54df24715 a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb
