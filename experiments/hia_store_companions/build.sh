#!/bin/bash
# Source material and four tools from a completed direct Store build.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
root=$(realpath -e -- "$1")
store=$(realpath -e -- "$2")
here=$(dirname "$(realpath -e -- "${BASH_SOURCE[0]}")")
out=$(realpath -m -- "$3")
for input in "$root" "$store" "$here"; do
    [[ "$out/" != "$input/"* ]] || exit 2
done
mkdir -m700 -- "$out"
cd "$out"
mkdir src
check() {
    local hash
    hash=$(sha256sum < "$1")
    [[ ${hash%% *} == "$2" ]] || { echo "mismatch $1" >&2; exit 1; }
}
run() {
    timeout 20 "./$1" 2>diagnostic
    [[ ! -s diagnostic ]]
}
while read -r digest name; do
    install -m500 "$store/$name" "$name"
    check "$name" "$digest"
done <<'TOOLS'
763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60 seed
f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501 direct
2d7328d87ab7aedc4d8c915d5f716dc9fe882df295a8cc781595206ad2e9cb88 transport
3ee9a1c77d46e01b4145bf43be0f7b019c44153638629e91eee86aa6d4c0b518 filter
TOOLS
while read -r source path; do
    file="src/${path##*/}"
    cp -- "$root/$path" "$file"
    check "$file" "$source"
done <<'SOURCES'
81b624dfe79689a9064201be5162cd825b2da820f40f4087079e644ce7a79134 examples/hia_bootstrap/agent_store/namespace_init.hepta
fdb9b0a6adaa1fd6e1107a0c8b6f7c77e5abb9e68dc4a6eac7f7350d4d9ef038 examples/hia_bootstrap/agent_store/namespace_init_packer.hepta
953b4ea4f6fe73d9a3a827459b00cdbb345be92276dc76752f1fbd23712a25fb examples/hia_bootstrap/agent_transaction_producer.hepta
86cdfad85008692006e4aa9112867d2049718629e1f4ada117604911587db394 examples/hia_bootstrap/agent_transaction_stager.hepta
cdc7cb485c14ad1cef57afd45330f95d97f8b7165bbd368fbad4db33b6c8e03d examples/hia_bootstrap/agent_transaction_stager_packer.hepta
813dc8ac8f6ebcdd14889ece42f8ab7b92a240aeacc50a2d582359fb85c989b2 examples/hia_bootstrap/agent_transaction_writer.hepta
b619995ad055ea2cdb129f6da87a1383221fb2ad3e948a7c9b5b20eed2d6777c examples/hia_bootstrap/elf_embed_image.hepta
39ce26a2f3e0e1c00f7cd1ffb99bb86c874ea58ea56ae58c8a779258b9ce905f examples/hia_bootstrap/elf_static_linker.hepta
37b3181373f9562e9df562df2b1d592c119fd719d904fe785191209e9a09d50e examples/hia_bootstrap/sqlite_agent_cost_sequence.hepta
67dab8387542f831308284fc757edf5018b92c4cd1c7c951ab9af0b3ec382417 examples/hia_bootstrap/sqlite_component_adapters.hepta
407018bcf0c91393bab31f926fcbcd10539d4796b8616966e505f6993f149a35 tools/hia_agent_store_init_syscalls.S
be64004fa69e71b6dde49d8bb6c72d1573958490cfc6e730666151582a273063 tools/hia_agent_transaction_stager_syscalls.S
ae875fbf6abbb525f4f173ff5b8da0deb2f7214659b6437fdfb91986f59313fb tools/hia_sqlite_component_input.S
a60700ee984f61823494f5d9cdfbca19da1316868e9357a6b0f6edc0be8dcb89 tools/hia_sqlite_component_start.S
SOURCES
while read -r source result tool; do
    cp -- "$here/$tool.hepta" "src/$tool.hepta"
    check "src/$tool.hepta" "$source"
    run direct < "src/$tool.hepta" > "$tool"
    check "$tool" "$result"
    chmod 500 "$tool"
done <<'FRAMERS'
d541c3c3aa680ad21a2ced900b2739934e20d34c438d26b52c4917cb278e1270 6759c6006cfb04806143b55a4a0c5e69c46e44eee6588da33e088169b8b70535 companion_frame
fe5210b6db3a3e16687f22bdadfd1795e78ee43955112033eea521dceee121a4 67dc480c72fe6241912e7d3a0add0dcf8b61fb9014183eb63ce8eef8603b2f2e link_filter
FRAMERS
while read -r result unit; do
    run seed < "src/$unit.hepta" > "$unit.flat"
    check "$unit.flat" "$result"
done <<'UNITS'
3a69390942d1af436cbdc82df95272eb0122cb3f890ba51209049a3da8dbd174 agent_transaction_producer
8fd3ef7ab96d0b45ce98b8ac61c2937ca584fab3d73f44110cbed2a9334e5709 agent_transaction_stager
7452dc2640a2a32818af8d7436819c53af45c265412d189db57820ca270d187f agent_transaction_stager_packer
910e04cd16742bf3eb71d3307806a08bce09d659c3ef09b389fea14bc19df2e7 agent_transaction_writer
b52206bd0a9b307d3b0dfeb6ad28f249fa57f2499386585fe4ed5f97ac014c1f elf_embed_image
86b554f693c3d04092b5940529d2be2bd3d2f2b24e30b8085ac96476955d7dca elf_static_linker
7e1b6a9e51a4cfc07b594151f99770c9522d0794945f13fb889d437efedec0f6 namespace_init
4225ccd187d2b1258e8d12ec1b9a86271d8daf5243c6fb2213d11f6c74f1a275 namespace_init_packer
e05939e6b731548b38f55bec385e1480a50cc2a46b396ffaeaaca626efda57e5 sqlite_agent_cost_sequence
e13f0b3643920c523e1a31bb58a5cda456558bd46dca43086db3d3c9c7a82d6e sqlite_component_adapters
UNITS
while read -r result unit binder name; do
    run transport < "$unit.flat" > "$unit.record"
    run "$binder" < "$unit.record" > "$name"
    check "$name" "$result"
    chmod 500 "$name"
done <<'BIND'
440dd73e630030ac3624d679e87307e9d3cae3e670d48a69de06b7465728cd06 agent_transaction_stager_packer filter agent_transaction_stager_packer
ad5d2d1f1f373ef373cc6a95c95d5fa34149871dae1e33bc1101e4339f23942e namespace_init_packer filter namespace_init_packer
4a7bbb94a0a2ad27fcdda4ed369fa24e65a3cb876c3ccf168547006ec8feae47 elf_embed_image filter elf_embed_image
78dde0949efd63144f4aa874196af1567eca7bbd7bb35a13b78549eba13c1ecc sqlite_component_adapters filter sqlite_component_adapters
5e3e4ca1cef66d53d4319e5ebe317d040cb9580841e662aafe08f8325fac5c5a elf_static_linker link_filter linker
BIND
frame() {
    local op=$1 expected=$2
    shift 2
    { printf %s "$op"; cat "$@"; } | run companion_frame > "$op.wire"
    check "$op.wire" "$expected"
}
frame I e653ac40b2ef22c184cae7a5e1b517a7866059bcf38e0ff0a0506616416d8e2e namespace_init.flat
run namespace_init_packer < I.wire > hia-agent-store-init
frame B aa8c1802a4f3524cf2b8068061c43c46e1b57f8fcc6b8976feecafa425018c26 agent_transaction_{writer,stager,producer}.flat
run agent_transaction_stager_packer < B.wire > hia-agent-batch-commit
frame E 08000d88adb2b9364e3f615050239ee582c590d4fbc4784102831cabe735cc52 sqlite_agent_cost_sequence.flat
run elf_embed_image < E.wire > cost.o
check cost.o 2bb7d10bef6667c81ab07bb7277f4d68cb9dc379b08432c9df4de6d1253514cb
for role in 0 1; do
    printf %s "$role" | run companion_frame > "$role.wire"
    run sqlite_component_adapters < "$role.wire" > "$role.reply"
done
check 0.reply a396e2e8cf81af51646274e3f8377176bfd06ffa11bc0ea3e3c419db41bdbf8e
check 1.reply 29645858e0cf64b4d001c1ca78c63241b00dd1ec66be265b09003b1a46376bc1
frame L dbb8267b7fe12d35f69a372e359115e9e5ad0672909d230d8f467031ca13113c 0.reply 1.reply cost.o
run linker < L.wire > hia-sqlite-agent-cost-sequence
check hia-agent-store-init 091475d6bb521c69541a10438f45fe17a28c58a36c6f3046c439516e6d0bd6e2
check hia-agent-batch-commit 8fe2d7cf27c24d8b304e29ea5a3b761812b895afd0628c9a743eb29fdb5f7985
check hia-sqlite-agent-cost-sequence 38e25a6d686369a2330914699bd232fa6042712d6257ff956e77ba8126037927
chmod 500 hia-agent-store-init hia-agent-batch-commit hia-sqlite-agent-cost-sequence
sha256sum hia-agent-store-init hia-agent-batch-commit hia-sqlite-agent-cost-sequence
