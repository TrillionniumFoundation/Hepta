#!/bin/bash
# Rebuild the separate historical-version renderer. Ordinary renderer is unchanged.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 2 ]]; then
    echo 'Usage: bash rebuild.sh PRIMITIVE_BUILD NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$2"
cp -- "$1"/{tuples,borrowed,render,borrowed.render.hepta} "$here"/{author.hepta,gate.hia.inc,profile.hia.inc,versions.hia.inc} "$2/"
cd -- "$2"
pin() {
    local sum
    sum=$(sha256sum < "$1")
    [[ $2 == "${sum%% *}" ]] || { echo "unexpected $1" >&2; exit 1; }
}
emit() {
    timeout -k 2 30 env -i PATH= "$1" < "$2" > "$3" 2> diagnostic
    [[ ! -s diagnostic ]]
    pin "$3" "$4"
}
pin tuples f5f2049d94439e6f6a6d60358bd9b1fce4195705a3b58df893fa839b450e2ece
pin borrowed a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb
pin render fa9af76760a8eed8638e55b79b7dbc526bfe4333470e8389ac722d7a7004ff6e
pin borrowed.render.hepta 8c06a14c5316a537676fc1fb25c182789959bbde055c565d5bc3bbbc0ead6366
pin author.hepta be8dd6dadd57e3cf189060ca1c9646ec50083f7e12dd3f658bf627b54f71982d
pin gate.hia.inc 3feb9a479c41dd3786b5dbee7ecc2abdeabc145ffa3a6f5e58d441db630e7b52
pin profile.hia.inc 67bb18c3e74acc1b9033dfe2f18bc6e6f8acfaac0734c055acf61a701fb68aba
pin versions.hia.inc d2a4f2829445ee21b2002b13e1837ce967a359880b566ee890d9feeb9a85deb9
chmod 500 borrowed tuples render
cat borrowed.render.hepta gate.hia.inc > request
pin request 3c1dd7922e59abc29de3cc46ebcaffba01c8a998f3f51600da17820405dbfc38
for compiler in tuples borrowed; do
    emit "./$compiler" author.hepta "$compiler.author" dc5b186eef447d6c7805f92140e916b97bf017c43acac56cd1ca0288277df38d
    chmod 500 "$compiler.author"
    emit "./$compiler.author" request "$compiler.inc" a1b6eb47fa5dbcc28cd4b360fd24cb8ed4c9d3094c5e2a0786198e47fa763ca8
    cat "$compiler.inc" profile.hia.inc versions.hia.inc > "$compiler.upgrade.hepta"
    pin "$compiler.upgrade.hepta" 7bdd1e05c3a7e1415e5363dc39fb120ce7a0bd8b2cb3020bdf79c3f5e7717ab7
    emit "./$compiler" "$compiler.upgrade.hepta" "$compiler.upgrade" 2bb13caa451bd91b4568a42aadbf0155ec115278e32f5ff419725da6e055ba5c
done
cmp tuples.upgrade.hepta borrowed.upgrade.hepta
cmp tuples.upgrade borrowed.upgrade
cp -- borrowed.upgrade upgrade
chmod 500 upgrade
sha256sum borrowed upgrade borrowed.upgrade.hepta
