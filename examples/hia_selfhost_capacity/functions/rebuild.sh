#!/bin/bash
# Build two bounded native stages for composite registration.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 ]]; then
    echo 'Usage: bash rebuild.sh PARAMETERS_BUILD HIA_BOOTSTRAP NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$3"
cp -- "$1"/{tuples,borrowed,borrowed.session.hepta} "$3/"
cp -- "$2"/{composite_function_admit,composite_outer_owner}.hepta "$3/"
cp -- "$here"/{resize.hepta,bind.hepta,envelope.hia.inc,payload.hia.inc,registry.hia.inc,dispatch.hia.inc} "$3/"
cp -- "$here/../borrowed/author.hepta" "$3/splice.hepta"
cp -- "$here/../parameters/task.hia.inc" "$3/"
cd -- "$3"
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
pin borrowed.session.hepta 4a5c6fd8d6e6934acd3fbd41d9f70122ef72a1e53c7deda08392c5fb1aeb36aa
pin splice.hepta 6e222bbc5be6219fe5e278f03cf37a594a0fa0a4a192a77ebbf7140bb2190b13
pin task.hia.inc 3e337de81c681fd9b10b0b8f68e49efc50637f6fea4fb22576f41d7de99892e4
pin composite_function_admit.hepta b962208aea9073f56441edfcc974aeeb3f4177c87a1cb5dbd77c79f976c02761
pin composite_outer_owner.hepta aff9284cc20048a896ede218567709aba5a39dfd665191b33023520579259007
pin resize.hepta 31489198f4dc3e6c490e8344bc92aeb92f157e53d1b0a696468e47f5d003faf2
pin bind.hepta 2909987c92106cb02883e9e4d162454ed76edbc3746e683fe14adc9323840331
pin envelope.hia.inc 7878ad947b598b02da84ff3d5df7d1f3c5d73790c3fc2c63c66e5e15843b7ea8
pin payload.hia.inc f3a23da62a19eda84cbdcddabfcede1d29472357ca1a8c50a04681a9f6d1784f
pin registry.hia.inc b15eef421494f6d5d456519474707343145c92c550bd5c66a50b2ad43d4c0781
pin dispatch.hia.inc 2ec2d5216c3974465065d51d1ee414e5f754dfec3c323d5540d63e569722371f
cat borrowed.session.hepta envelope.hia.inc > input
pin input 3b28e9a7a2da07c633d4c79c904ec8ca4336c634bd648c1fec0120374bb62953
chmod 500 tuples borrowed
for compiler in tuples borrowed; do
    emit "./$compiler" resize.hepta "$compiler.resize" a1af44db1cc8220daf644301031ed03a6d5c7e340ef58a71df198c55c514d013
    chmod 500 "$compiler.resize"
    emit "./$compiler.resize" splice.hepta "$compiler.author.hepta" 10a0c33963d2484dfd39a1fbdb21770db5f8336d806c1a0b144072258497a0f6
    emit "./$compiler" "$compiler.author.hepta" "$compiler.author" 6596ce3870e6ded8e98d1de3d41b1bef785ad9da25e4af43de7fa09d89e74d38
    chmod 500 "$compiler.author"
    emit "./$compiler.author" input "$compiler.envelope.hepta" c85af1030f3cbccb1c856499bd1c160042665c58e723de92b1c74beb414dd4d8
    emit "./$compiler" "$compiler.envelope.hepta" "$compiler.envelope" 789739336029e91aefd271f2803740a78ed56f8a81aacfbb6f5323e7db155cee
    emit "./$compiler" bind.hepta "$compiler.bind" dfd4a9c57a4584b43b3bd2a95c1232a05e83b0873f6cfe51916b8f6cbb431231
    chmod 500 "$compiler.bind"
    {
        cat payload.hia.inc registry.hia.inc dispatch.hia.inc
        for source in task.hia.inc composite_function_admit.hepta composite_outer_owner.hepta; do
            timeout -k 2 30 env -i PATH= "./$compiler.bind" < "$source" 2> diagnostic
            [[ ! -s diagnostic ]]
        done
    } > "$compiler.admission.hepta"
    pin "$compiler.admission.hepta" 714d1afc2582539c45824b834a5fa927115dea81bc40cd3c0c200887b18b4b04
    emit "./$compiler" "$compiler.admission.hepta" "$compiler.admission" 23f9e7eb5057039cb0f7220e946953d1cab272004369362e973ba6b403864c4d
done
for program in envelope admission; do
    cmp "tuples.$program.hepta" "borrowed.$program.hepta"
    cmp "tuples.$program" "borrowed.$program"
    cp -- "borrowed.$program" "$program"
    chmod 500 "$program"
    sha256sum "$program" "borrowed.$program.hepta"
done
