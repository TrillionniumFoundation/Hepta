#!/bin/bash
# Link only the two frozen pairs. Prefixes and individual bodies are never run.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 4 ]]; then
    echo 'Usage: bash rebuild.sh BORROWED_BUILD DIRECT_BUILD FUNCTIONS_BUILD NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$4"
cp -- "$1"/{tuples,borrowed,borrowed.hepta} "$4/"
cp -- "$2"/{composite_function_admit,composite_outer_owner}.hepta.flat "$4/"
cp -- "$3"/{envelope,admission,borrowed.bind} "$4/"
cp -- "$here"/{resize.hepta,body.hepta,edits.hia.inc,join.hia.inc,modules.hia.inc} "$4/"
cp -- "$here/../borrowed/author.hepta" "$4/"
cp -- "$here/../parameters/task.hia.inc" "$4/"
cp -- "$here"/../functions/{payload,registry,dispatch}.hia.inc "$4/"
cd -- "$4"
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
pin borrowed.hepta 1a00c47abc4b952c9eaae959ef9e5b9833458d30db26f1ea82a34ec54df24715
pin author.hepta 6e222bbc5be6219fe5e278f03cf37a594a0fa0a4a192a77ebbf7140bb2190b13
pin borrowed.bind dfd4a9c57a4584b43b3bd2a95c1232a05e83b0873f6cfe51916b8f6cbb431231
pin envelope 789739336029e91aefd271f2803740a78ed56f8a81aacfbb6f5323e7db155cee
pin admission 23f9e7eb5057039cb0f7220e946953d1cab272004369362e973ba6b403864c4d
pin composite_function_admit.hepta.flat ccae26e46d2a39e623dd17fd8f1171f8ebc28b279e03bec42c27bc90008c5694
pin composite_outer_owner.hepta.flat c49502758cf5017263842dc373a64177a59afba6b338019bcc1af333e22c667f
pin task.hia.inc 3e337de81c681fd9b10b0b8f68e49efc50637f6fea4fb22576f41d7de99892e4
pin resize.hepta fcbb894d8b9f341a541eb9d662096e8cdde5f165e1859509febe0907ad5375e6
pin body.hepta c0cb4515b82eb56c86173a2435089a402c035b678c62afac70ecb1c4ae8bc947
pin edits.hia.inc 92bddf69616bec6f64d9cd6294a288be32f9a6bff8462004ad391311c8a21593
pin join.hia.inc cc90396ec2c5f462bdb399b76474f526ec252494b74643c74d579c96746273ea
pin modules.hia.inc 3281d07d30cae0d30925db2322990e4b6d53fea1284fb2e1524d9f89714b8021
cat borrowed.hepta edits.hia.inc > request
pin request 29c8723dc101dfce1af4282d350c47259dde079f4fd07b34f266e5f1c4c29c19
chmod 500 tuples borrowed borrowed.bind
{
    cat payload.hia.inc registry.hia.inc dispatch.hia.inc
    timeout -k 2 30 env -i PATH= ./borrowed.bind < task.hia.inc 2> diagnostic
    [[ ! -s diagnostic ]]
    cat modules.hia.inc
} > admission.hia.inc
pin admission.hia.inc fea090bd0d0ce3402e3a2e1e2588fba92836143b5396a98b2895695e7f8adc25
for cc in tuples borrowed; do
    emit "./$cc" resize.hepta "$cc.resize" e2c6679dc251bcd8a22cc9f0e90ae84e62e49393946c09e8763bab8b2323c448
    chmod 500 "$cc.resize"
    emit "./$cc.resize" author.hepta "$cc.author.hepta" 9224f4fa213b99f5f6ba63ee5b29b6eb391012d83b786f56fc2a2385d6b6448c
    emit "./$cc" "$cc.author.hepta" "$cc.author" d8ef7d17db82c396b09a9ab4cdec0cb1df415d1baf9b6f0342c615c407ab6f16
    chmod 500 "$cc.author"
    emit "./$cc.author" request "$cc.link.hepta" 4fe07985260f81a4cca59936aac87a311d41d9aca1a4892a1883bbb7265fa4c0
    emit "./$cc" "$cc.link.hepta" "$cc.link" 7e63ccece55436a1ae15fc25936998423fbdaad03cd55a1c7138ca543c189d49
    emit "./$cc" body.hepta "$cc.body" dbad5a29779cbdf7780172bd37f07c4f6ce6785905e86fc0e353a9047bebf361
    chmod 500 "$cc.link" "$cc.body"
    emit "./$cc.link" admission.hia.inc "$cc.a" 2598cf0b4aceec6d51ec0b7ad570a6ec2d51d0eb8da53bcb00042850bb03cfa3
    emit "./$cc.body" composite_function_admit.hepta.flat "$cc.a0" d5fa65972687f59ca3f6f925f5c346c2d79621f246953b78baa115784cdf5ceb
    emit "./$cc.body" composite_outer_owner.hepta.flat "$cc.b0" 11d0de46af73de6ed18b0a37a2039c8859f5052dd8833f138547f9227f0ab2e9
    cat "$cc.a" "$cc.a0" "$cc.b0" > "$cc.admission"
    cmp "$cc.admission" admission
    emit "./$cc.link" join.hia.inc "$cc.m" ee1a342627b490cb4e83b123e038ef42835aa9f89c894076b3eaec42d6fc111e
    emit "./$cc.body" envelope "$cc.m0" 8ab102095b7b46914e280bbd9553273652cf69da5eff6297bebfaf6594634314
    emit "./$cc.body" "$cc.admission" "$cc.m1" 9117acb6376c02259ecf34c6f466a1c1e524eefbbe0d5f7f4ef67afc5b519e48
    cat "$cc.m" "$cc.m0" "$cc.m1" > "$cc.pipeline"
    pin "$cc.pipeline" 66cfe55cae690c3b6bc59e7c065b74c834d443ab2995611d0c5d4ee387a493e5
done
for unit in link.hepta link body admission pipeline; do
    cmp "tuples.$unit" "borrowed.$unit"
done
cp -- borrowed.pipeline pipeline
chmod 500 pipeline
sha256sum borrowed.link.hepta borrowed.link borrowed.body borrowed.admission pipeline
