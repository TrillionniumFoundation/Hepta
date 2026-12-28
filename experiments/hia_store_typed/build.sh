#!/bin/bash
# Assemble a typed host's sealed Store from pinned HIA components.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 4 && $1 == /* && $2 == /* && $3 == /* && $4 == /* ]] || exit 2
host=$(realpath -e -- "$1")
engine=$(realpath -e -- "$2")
aux=$(realpath -e -- "$3")
out=$(realpath -m -- "$4")
here=$(dirname "$(realpath -e -- "${BASH_SOURCE[0]}")")
for root in "$here" "$host" "$aux" "$engine"; do
    [[ "$out/" != "$root/"* ]] || exit 2
done
mkdir -m700 "$out"
cd "$out"
mkdir src release
check() {
    local hash
    hash=$(sha256sum < "$1")
    [[ ${hash%% *} == "$2" ]] || { echo "mismatch $1" >&2; exit 1; }
}
run() {
    timeout 20 "./$1" 2>"$1.err"
    [[ ! -s "$1.err" ]]
}
while read -r digest name; do
    install -m500 "$aux/$name" "$name"
    check "$name" "$digest"
done <<'TOOLS'
763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60 seed
f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501 direct
3ee9a1c77d46e01b4145bf43be0f7b019c44153638629e91eee86aa6d4c0b518 filter
2d7328d87ab7aedc4d8c915d5f716dc9fe882df295a8cc781595206ad2e9cb88 transport
4a7bbb94a0a2ad27fcdda4ed369fa24e65a3cb876c3ccf168547006ec8feae47 elf_embed_image
78dde0949efd63144f4aa874196af1567eca7bbd7bb35a13b78549eba13c1ecc sqlite_component_adapters
5e3e4ca1cef66d53d4319e5ebe317d040cb9580841e662aafe08f8325fac5c5a linker
TOOLS
cp "$here/typed_frame.hepta" src/
check src/typed_frame.hepta 8545a6d4b3631f7ed2c0f122f9d659f5bf917c9a09f5e80b274288463133696d
run direct < src/typed_frame.hepta > frame
check frame 4b4c80b7e8aa4710821520fb5f48296d1468177b9a6329bdb421a90cd0f57bff
chmod 500 frame
while read -r pin item; do
    cp "$host/tools/$item" src/
    check "src/$item" "$pin"
done <<'ADAPTERS'
14072c79f1892cafe5770a4f48b138b70ba0170c5ac2236c13a74b7aeed5c01b hia_agent_artifact_capture_start.S
1af04ad83355fbbb3a5a8760b1c900e5d4b9b1f0d163ce8dea89a7e2cae7bf2a hia_agent_artifact_capture_read.S
cafd36dea5c13a6ec0dfa86c57ac5804b4c8d620d4af1aa3320a91a441718428 hia_artifact_publication_syscalls.S
ADAPTERS
while read -r pin result name; do
    cp "$host/examples/hia_bootstrap/$name.hepta" src/
    check "src/$name.hepta" "$pin"
    run seed < "src/$name.hepta" > "$name.flat"
    check "$name.flat" "$result"
done <<'UNITS'
8ec95151e68ecec99c35b14e1a08a1335a03ad8df86a5e612a12bd2e216f5783 0cead26c25b9057500d20ceb2407fd5a4c9b586eb6b80e476d64799d25f96b72 agent_artifact_capture
65e404af3d5c7026176f28d17c9b9613cdc7ef9e84ff457c884f52b55fd1eea5 55cb31331cc92a9cb2b68b164fa62b0c8fff34d4984266ff0c24b968254f9d2d artifact_publication_policy
85ad024add457f8eb9afe5d70edb8ca303292320751932e6aa6cccecda7eeaaf d8b7d097e4808a4327e6e9e231456c5da850d6b55fa08fc78824a48bc06f8593 artifact_publication_packer
80df3148e5dc8df8ab4c43e5d1edd1b4057dcdcffe5a06c3635bfee17a779054 e4ccd9d878c3a771e433d3c1a3b00b7cc17c50e4fdfa9b2cec3e292a3f481e48 sha256_stream
UNITS
for i in 2 3; do
    printf %s "$i" | run frame > "$i.wire"
    run sqlite_component_adapters < "$i.wire" > "$i.reply"
done
check 2.reply 6948a8023786149efd675d79b06db9d852d0b5369fa99e4fc8f77fe9ae7ef0a1
check 3.reply 717a2fe71e9f457e5a39dc6d98ddfe155436546b4635c1de22e4cd2e6a0998d0
{ printf E; cat agent_artifact_capture.flat; } | run frame > E.wire
check E.wire f121db25ddaaccddae187eb5d837d963d6e48d316fb725c04d3d665a7f812f0b
run elf_embed_image < E.wire > capture.o
check capture.o e4bf170244a36edf3cf5073e8577bcf26e4d2860797b0e59bd1a2ee55c3a0904
{ printf L; cat 2.reply 3.reply capture.o; } | run frame > L.wire
check L.wire 5eecaab51d1f6556ff120c8c82e54a75061ade69e8f85233872084d89941354f
run linker < L.wire > release/hia-agent-artifact-capture
check release/hia-agent-artifact-capture 8d90262832d879b0a0a4fc1db97e643ce38a985be5d302018646eb0dea3f9fe9
run transport < artifact_publication_packer.flat | run filter > publish
check publish 406fda85538865573897d8cd37506589d66f4758cb4b108b4fd8d927df58c2e2
chmod 500 publish
{ printf P; cat artifact_publication_policy.flat sha256_stream.flat; } | run frame > P.wire
check P.wire ba28f858763ff6c7339a67e0ae790f5cff87e8fee957b5ad0f3ecde671aba807
run publish < P.wire > release/hia-artifact
check release/hia-artifact 8ff9106e08e231484dfa1be805a33002b354d64f85995d507d0908c68ef80116
install -m500 "$engine/hia-agent-store" "$aux"/{hia-agent-store-init,hia-agent-batch-commit,hia-sqlite-agent-cost-sequence} release/
install -m400 "$engine"/modules/module-{0,1,2,3}.bin release/
check release/hia-agent-batch-commit 8fe2d7cf27c24d8b304e29ea5a3b761812b895afd0628c9a743eb29fdb5f7985
check release/hia-sqlite-agent-cost-sequence 38e25a6d686369a2330914699bd232fa6042712d6257ff956e77ba8126037927
check release/hia-agent-store 133d2faea38dca23389eaaa3e1616c8b3231cc93f3269738a9b35bd566e2041e
check release/hia-agent-store-init 091475d6bb521c69541a10438f45fe17a28c58a36c6f3046c439516e6d0bd6e2
check release/module-0.bin dfc3c6707417f5c2f072b5928f3ad2807e7a9f9b52b46b9c9ba17779abdafd9d
check release/module-1.bin 1f9e39e9bed039f96aed1dc2aa11888a8a8571dfc3c3532fbb7eeed64071b338
check release/module-2.bin 42c32ac46151bdc95ccc68b38e19b50cfeaa69416f376eed7935ffaef8781cf6
check release/module-3.bin df0d20a814381c3a5a7b733e2c99bb66b6f7ad13c63a73ca6b44213644d18a39
chmod 500 release/hia-agent-artifact-capture release/hia-artifact release
(cd release; sha256sum *)
