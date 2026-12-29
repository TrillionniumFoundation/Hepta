#!/bin/bash
# Rebuild the first composite constructor continuation from the previous native sources.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 2 ]]; then
    echo 'Usage: bash rebuild.sh COMPOSITE_BUILD NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$2"
cp -- "$1"/{tuples,borrowed,borrowed.packet.hepta,composite_constructor_owner.hepta,composite_constructor_render.hepta,composite_types.hepta} "$2/"
cp -- "$here"/{author.hepta,share.hepta,entry.hia.inc,frames.hia.inc,serialize.hia.inc} "$2/"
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
pin borrowed.packet.hepta e09a1ebd0d65d6fc0c75aa1647a204ccf69d90826c67348ca4fbe34502b86856
pin composite_constructor_owner.hepta a58f1eb0a18b7631dc7e711fbc369b9fe7990b9c7fd8a7f8bef35fe1f203ea20
pin composite_constructor_render.hepta 24493cfe761d233bd2fe9d39e701ae828f8b3fa4f6f23fb8a9b38eb2c2cc50ab
pin composite_types.hepta 612aad09a6418ce1389f582709cd0ce6ffd01c9a9a77d5828acc751c90bbc395
pin author.hepta 6f63500137aa8ac984aa6c7251689b84bf53b7287189b08abb6fc431a2430efc
pin share.hepta 51a951b0984e4dcd0947dc37911d2d070c5b2a00c47f2ccb63ffd729be4833f3
pin entry.hia.inc dae0ff6117483a35768a67e8a38fb36c1bf649eb612f958bca36ab1538110302
pin frames.hia.inc 73a0836e60b9129fd9504bac90444b9affaaf12b67a3396dc387f6dfa85ad3e1
pin serialize.hia.inc c4b558532e7f0046bd86b786177c2290a384afe939513bbf276fa7e7e168d046
chmod 500 tuples borrowed
for compiler in tuples borrowed; do
    emit "./$compiler" author.hepta "$compiler.author" 27421d03f71dd593e7a7b4fc66c4a12b59dde56bdab2cd9af0b99ce2902a2e32
    emit "./$compiler" share.hepta "$compiler.share" fc343d8decb37f1f7cd599f25a0e0a1fa871ef55a0ae2ca2e06c2c16bc2609c7
    chmod 500 "$compiler.author" "$compiler.share"
    {
        printf 'hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n'
        cat entry.hia.inc frames.hia.inc serialize.hia.inc
        for module in borrowed.packet composite_constructor_owner composite_constructor_render composite_types; do
            timeout -k 2 30 env -i PATH= "./$compiler.author" < "$module.hepta" 2> diagnostic
            [[ ! -s diagnostic ]]
        done
    } > "$compiler.merged.hepta"
    pin "$compiler.merged.hepta" 40dcbdc6a970dbe0eb3e38e783096d6172939dffe2b2549cacf2dca6a90a6ad5
    emit "./$compiler" "$compiler.merged.hepta" "$compiler.merged" 87d9b96b138da15b766b7558ace7ca2c46afa58551f2dab4b0767eb682e25724
    emit "./$compiler.share" "$compiler.merged.hepta" "$compiler.shared.hepta" 27f4abd62efb15e5eb402862f40635043d00e4fd7727adf53744723e1c5aa8cc
    emit "./$compiler" "$compiler.shared.hepta" "$compiler.shared" 6fb09c8ea7df650c9a8a90cc23a25abc270fae6d3bcc6ce4c877aff35b2a46ee
done
cmp tuples.shared.hepta borrowed.shared.hepta
cmp tuples.shared borrowed.shared
cp -- borrowed.shared handoff
chmod 500 handoff borrowed.merged
sha256sum handoff borrowed.shared.hepta
