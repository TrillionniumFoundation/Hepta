#!/bin/bash
# Linux x86-64. The initial executable and every compiler it generates use stdin/stdout.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
root=$(realpath -e -- "$1")
work=$(realpath -m -- "$3")
[[ "$work/" != "$root/"* ]] || exit 2
mkdir -m 700 -- "$work"
here=$(dirname "$(realpath -e -- "$0")")
cd "$work"
check() {
    printf '%s  %s\n' "$2" "$1" | sha256sum --check --strict --quiet -
}
run() {
    timeout 20 "./$1"
}
refuse() {
    local rc=0
    run "$1" > refused.out 2> refused.err || rc=$?
    [[ $rc == 2 && ! -s refused.out && ! -s refused.err ]]
}
copy() {
    cp -- "$root/examples/hia_bootstrap/$1.hepta" "$2"
    check "$2" "$3"
}
cp -- "$2" seed
check seed 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
chmod 500 seed
mkdir src
copy selfhost_keyword_table src/init a7c653feddfef6c797d59568b6a23933987f0bbc515dc4e0c432d8dea31e22f2
copy selfhost_keyword_core src/core d11de980c66837a99f2fd8328b7ba4ad505c31d08f0cab6a035e9b79cfd9a942
copy selfhost_keyword_bundle_packer src/unit d9e42e487538a1084fde57e73afe31b521864a522c549934993fccc3b74c1d41
copy keyword_packer_cli src/packer f227c2a4554edcbcb8faef0ee561b02505b77802980d9495ddeabf1c5d1e980e
copy keyword_frame src/frame 3f4ee041925ed70a5a6eb0f862a567e7954566d032aa2d2dd23830a95c9b527b
cp -- "$here/change_frame.hepta" src/edit
check src/edit 8dfa1e8c9b3b3139db4ac0681914e8921e40083418503e7da07d4ea02cc1291b
run seed < src/edit > change
check change 79222fbfbe8322a5ff40390ea36b13f5c7b9cf253e62b9d93298403bbed29086
chmod 500 change
run change < src/core > src/modified
check src/modified 3d227f90eb93ba0f317b6f685051c9ba4203951edd0aea2b47e7d545e7c3c643
refuse change < src/modified
refuse change < src/init
{ cat src/core; printf '!'; } | refuse change
cp -- "$here/products.sha256" products.sha256
check products.sha256 ea9cf3400c97f313ae8e07f8190ff7a22e3957a053501c65d17c226fcc840fc9
declare -A pins
while read -r digest name; do pins[$name]=$digest; done < products.sha256
[[ ${#pins[@]} == 72 ]]
compile=seed
core=core
for label in E1 E2 E3 M1 M2 M3 R1 R2 R3; do
    case "$label" in
        M1) core=modified ;;
        R1) core=core ;;
    esac
    mkdir "$label"
    for u in init unit frame packer; do
        run "$compile" < "src/$u" > "$label/$u"
    done
    run "$compile" < "src/$core" > "$label/core"
    [[ $(stat -c %s "$label/init") == 68165 ]]
    for u in init unit core packer frame; do
        check "$label/$u" "${pins[$label/$u]}"
    done
    chmod 500 "$label/packer" "$label/frame"
    for product in flat object compiler; do
        case "$product" in
            flat) tag='\000' ;;
            object) tag='\001' ;;
            compiler) tag='\002' ;;
        esac
        { printf '%b\105\012\001\000\000\000\000\000' "$tag"; cat "$label/init" "$label/core"; } |
            run "$label/frame" > "$label/$product.frame"
        run "$label/packer" < "$label/$product.frame" > "$label/$product"
    done
    printf '\003\105\012\001\000\000\000\000\000!!' | refuse "$label/frame"
    printf invalid | refuse "$label/packer"
    for u in flat object compiler; do
        check "$label/$u" "${pins[$label/$u]}"
    done
    sha256sum "$label"/{init,unit,core,frame,packer,flat,object,compiler}
    compile=$label/compiler
    chmod 500 "$compile"
done
for product in init unit frame packer core flat object compiler; do
    for other in E2 E3 R2 R3; do cmp "E1/$product" "$other/$product"; done
    cmp "M2/$product" "M3/$product"
done
copy selfhost src/original 30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35
cp -- "$root/experiments/hia_agent_rebuild/agent_rebuild.hepta" src/record
check src/record b7528ad3cc768fdf6489a177f5c5a8c01b9bc96e80bce39610958e44aa4801c0
run R3/compiler < src/record > record
check record 285d3740d8593cfd7f3ceb967d266bb48dbb902d09d6ae2a67f7d9ef43d251ea
chmod 500 record
{ printf S; cat src/original; } | run record | run R3/compiler > recovered
cmp recovered seed
chmod 500 recovered
run recovered < src/original > original.flat
check original.flat b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
sha256sum -c --strict --quiet products.sha256
echo HIA_KEYWORD_RECOVERY_PASS
