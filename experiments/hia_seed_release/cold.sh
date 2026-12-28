#!/bin/bash
# Cold build from a native compiler and text. Nothing invokes a host compiler.
set -eu -o pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
root=$(realpath -e -- "$1")
src="$root/experiments"
work=$(realpath -m -- "$3")
[[ "$work/" != "$root/"* ]] || exit 2
mkdir -m 700 -- "$work"
cd -- "$work"
check() {
    local sum
    sum=$(sha256sum < "$1")
    [[ ${sum%% *} == "$2" ]] || { echo "unexpected $1" >&2; exit 1; }
}
cp -- "$2" seed
seed_pin=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
check seed "$seed_pin"
chmod 500 seed
bash "$src/hia_m3_agent/standalone.sh" "$root" "$work/seed" "$work/bootstrap"
g="$work/bootstrap/private/g3"
check "$g/compiler" "$seed_pin"
bash "$src/hia_wide_direct/native.sh" "$root" "$g/compiler" "$work/direct"
bash "$src/hia_direct_bundle/build.sh" "$root" "$work/direct" "$work/products"
mkdir -m 700 -- tools releases
install -m 500 -- "$g/compiler" tools/hia-compiler
install -m 500 -- "$g/hia-release" tools/hia-release
install -m 500 -- "$g/hia-select" tools/hia-select
install -m 500 -- "$work/products/service.elf" tools/hia-mcp-service
check tools/hia-mcp-service 00de8bf92a036a1dcc17d4016b8f79e6c2543ec0eaa96dcec54838d56eecb84a
check tools/hia-compiler "$seed_pin"
check tools/hia-release 7e9308354b35debe06b440b4b2561d586c325c440c63c6dcfe1c6302a7cde7a9
check tools/hia-select 109cd418eec4b992e010af885e1d81cf99db29b0c22087ee2434cc2696a60556
# A compiler and the newly built Agent must agree on every auxiliary command.
rebuild() {
    check "$src/$2" "$3"
    timeout 20 "$g/exec" assemble < "$src/$2" > "tools/$1"
    timeout 20 "$g/compiler" < "$src/$2" > "$1.cross"
    cmp "tools/$1" "$1.cross"
    check "tools/$1" "$4"
    chmod 500 "tools/$1"
}
rebuild hia-planner hia_native_partition/partition.hepta 6043d84a68df495c0bbdcc1fbead863460708230054c4161e2fe0ac247d060a8 9724ebb67c30cbc21bd5b34f647cfd654fdc2d4377fcc04edaea6d462328070f
rebuild hia-writer hia_workspace_writer/writer.hepta 58b65a2ff34eeb7bfc7986fc0d731c3c004a9d4e09dc70e91577f36bbb64289c f50a33c484fe5aaf5580334900dbb5da45da70ef8618a8f78c5cbc29e34fbef9
rebuild hia-pack hia_mcp_release/pack.hepta cffe8e4f5da1d68b7f53e9420fc37dacc0c22fbab59c0e24c80b7b63e2f25587 145215e3d7fd9eb9f4df4f3a9145c17775de2ad84df85c97b7d15bdd669dc399
names=(hia-compiler hia-mcp-service hia-native hia-pack hia-planner hia-release hia-select hia-writer)
stream() {
    local folder=$1 agent=$2 item offset i=0
    local -a files=() sizes=()
    for name in "${names[@]}"; do
        item="$folder/$name"
        if [[ $name == hia-native ]]; then item=$agent; fi
        files+=("$item")
        sizes+=("$(stat -Lc %s -- "$item")")
    done
    for item in "${files[@]}"; do
        for ((offset=0; offset<sizes[i]; offset+=524288)); do
            {
                printf '%08d' "$i" "$offset" "${sizes[@]}"
                dd if="$item" bs=524288 skip=$((offset/524288)) count=1 iflag=fullblock status=none
            } | timeout 20 "$folder/hia-pack"
        done
        i=$((i+1))
    done
}
flat=3d9f7b971fed7fd344d0a0c4c7d558f7091a1acf04278b254ead83c2546fc43d
exec=5f41d2547479bed205590d1447eae0e10ac19796eea8b3f094e59d08a6f1a538
for profile in flat exec; do
    stream "$work/tools" "$g/$profile" > "$profile.pack"
    check "$profile.pack" "${!profile}"
done
store="$work/releases"
current="$work/tools"
expect() {
    local code=$1 rc=0
    shift
    timeout 20 "$@" > refusal 2> error || rc=$?
    [[ $rc == "$code" && ! -s refusal ]]
}
verify() {
    local seq=$1 key=$2 profile=$3 n target file
    local installed="$store/$key"
    timeout 20 "$current/hia-select" verify "$store" "$seq" "$key" < "$profile.pack" > "verified-$seq.json"
    [[ $(find "$installed" -mindepth 1 -maxdepth 1 | wc -l) == 8 ]]
    for n in "${names[@]}"; do
        file="$installed/$n"
        target="$work/tools/$n"
        if [[ $n == hia-native ]]; then target="$g/$profile"; fi
        [[ -f $file && ! -L $file && $(stat -c %a "$file") == 500 ]]
        cmp "$file" "$target"
    done
    stream "$installed" "$installed/hia-native" | cmp - "$profile.pack"
    timeout 20 "$installed/hia-native" capabilities > "capabilities-$seq.json"
    if [[ $profile == flat ]]; then
        expect 2 "$installed/hia-native" assemble < "$src/hia_mcp_release/pack.hepta"
        [[ -s error ]]
        timeout 20 "$installed/hia-native" assemble < "$root/examples/hia_bootstrap/selfhost.hepta" > "again-$seq.raw"
        check "again-$seq.raw" b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
    else
        timeout 20 "$installed/hia-native" assemble < "$src/hia_mcp_release/pack.hepta" | cmp - "$installed/hia-pack"
    fi
    timeout 20 "$installed/hia-compiler" < "$src/hia_workspace_writer/writer.hepta" | cmp - "$installed/hia-writer"
    timeout 20 "$installed/hia-select" verify "$store" "$seq" "$key" < "$profile.pack" | cmp - "verified-$seq.json"
    current=$installed
    echo "$seq $profile $key"
}
expect 11 "$current/hia-release" install "$store" "$exec" < flat.pack
[[ ! -e $store/$exec ]]
timeout 20 "$current/hia-release" install "$store" "$flat" < flat.pack > install-1.json
timeout 20 "$current/hia-select" activate "$store" 0 - "$flat" < flat.pack > change-1.json
verify 1 "$flat" flat
timeout 20 "$current/hia-release" install "$store" "$exec" < exec.pack > install-2.json
timeout 20 "$current/hia-select" activate "$store" 1 "$flat" "$exec" < exec.pack > change-2.json
verify 2 "$exec" exec
expect 19 "$current/hia-select" activate "$store" 1 "$flat" "$exec" < exec.pack
expect 11 "$current/hia-select" rollback "$store" 2 "$exec" "$flat" < exec.pack
timeout 20 "$current/hia-select" verify "$store" 2 "$exec" < exec.pack | cmp - verified-2.json
timeout 20 "$current/hia-select" rollback "$store" 2 "$exec" "$flat" < flat.pack > change-3.json
verify 3 "$flat" flat
cmp capabilities-1.json capabilities-3.json
check seed "$seed_pin"
sha256sum verified-*.json capabilities-*.json
echo HIA_SEED_TO_DIRECT_RELEASE_PASS
