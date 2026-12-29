#!/bin/bash
# Reuse the bounded splice author to produce the constructor session loop.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 2 ]]; then
    echo 'Usage: bash rebuild.sh CONTINUATION_BUILD NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$2"
cp -- "$1"/{tuples,borrowed,borrowed.shared.hepta} "$2/"
cp -- "$here"/{resize.hepta,edits.hia.inc,advance.hia.inc,response.hia.inc,task.hia.inc} "$2/"
cp -- "$here/../borrowed/author.hepta" "$2/splice.hepta"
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
pin borrowed.shared.hepta 27f4abd62efb15e5eb402862f40635043d00e4fd7727adf53744723e1c5aa8cc
pin splice.hepta 6e222bbc5be6219fe5e278f03cf37a594a0fa0a4a192a77ebbf7140bb2190b13
pin resize.hepta 3fa22d1a6c771ab7147449eda789abc6db582f1b2e1f564fd2e35f32876f60e7
pin edits.hia.inc a0562ced32e3aac0c0c84df024b21d90a77ab41edb02c54c63a328fad94d8a54
pin advance.hia.inc 18b93fcfb54dcb3f27295b1b15c12c0e28d39c67809e81866e582f75faa0eaff
pin response.hia.inc fac2493fd43f3761613eb8569591c6502a6d414c763291a40f16acc5f7120393
pin task.hia.inc 3e337de81c681fd9b10b0b8f68e49efc50637f6fea4fb22576f41d7de99892e4
cat borrowed.shared.hepta edits.hia.inc > input
pin input 42a62707deb42c03a8ce8461e81c73b8570803a6724331442f38a6e630784a91
chmod 500 tuples borrowed
for compiler in tuples borrowed; do
    emit "./$compiler" resize.hepta "$compiler.resize" 963508dd5b4d80424ce852a35f980fa9b4ae135d78889e8a58144b69be0a745a
    chmod 500 "$compiler.resize"
    emit "./$compiler.resize" splice.hepta "$compiler.author.hepta" 64df1893647e2759450d7767c1b4cd9f16fe28374af5c32a7c1e27a37d826eee
    emit "./$compiler" "$compiler.author.hepta" "$compiler.author" 86764ca373bc38a7ab5c9019ea88eb4fd724cb30ff02c408487b4c789c6b46c7
    chmod 500 "$compiler.author"
    emit "./$compiler.author" input "$compiler.base.hepta" f165b8ae33ddc3eb1ff71ee0b94b990d062df70f08f9f582e6f62a9639abe0f6
    cat "$compiler.base.hepta" advance.hia.inc response.hia.inc task.hia.inc > "$compiler.session.hepta"
    pin "$compiler.session.hepta" 4a5c6fd8d6e6934acd3fbd41d9f70122ef72a1e53c7deda08392c5fb1aeb36aa
    emit "./$compiler" "$compiler.session.hepta" "$compiler.session" 685effdf0d9f9a0cf0d1cdd050840f5a013c850de55c4a4b73da657d4dc0f876
done
cmp tuples.session.hepta borrowed.session.hepta
cmp tuples.session borrowed.session
cp -- borrowed.session constructor
chmod 500 constructor
sha256sum constructor borrowed.session.hepta
