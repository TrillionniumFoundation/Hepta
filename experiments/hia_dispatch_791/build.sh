#!/bin/bash
# Build through native HIA only, then verify three complete in-process rebuilds.
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/bin
umask 077
[[ $# == 5 ]] || { echo "usage: build.sh HEPTA EXTENDED FP64_DIR WIDE_DIR NEW_DIR" >&2; exit 64; }
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$1")
seed=$(realpath -e -- "$2")
fp=$(realpath -e -- "$3")
wide=$(realpath -e -- "$4")
out=$(realpath -m -- "$5")
mkdir -m 700 -- "$out"
cd -- "$out"
mkdir -m 700 src objects
check() {
    local got
    got=$(sha256sum < "$1")
    [[ ${got%% *} == "$2" ]] || { echo "unexpected digest of $1" >&2; exit 1; }
}
run() {
    timeout 180 prlimit --as=134217728 --core=0 --cpu=90 --stack=8388608 --fsize=8388608 \
        env -i PATH='' LC_ALL=C "./$1" 2>diagnostic
    [[ ! -s diagnostic ]]
}
word() {
    local i v=$1
    for ((i=0; i<8; i++)); do
        printf '%b' "\\$(printf '%03o' "$((v & 255))")"
        v=$((v >> 8))
    done
}
blob() {
    word "$(stat -c %s -- "$1")"
    cat -- "$1"
}
modules=(prefix normalize.flat shared.flat frontend.flat gate.flat admit.flat version.flat
         render.flat render-flat.flat enum lower pack linker fp64 wide legacy)

install -m 500 -- "$seed/hia-self" initial
check initial 4cc7618f19d810c6c7693d06bf2044a23f905d463a0c622206fc073f0f5883d2
check "$seed/rebuild.bundle" 89232257cc0c6c0e4834a0c2ecb748f73ff930f527255a9942ed7ac75d772f6d
for name in "${modules[@]:0:11}" linker; do
    install -m 400 "$seed/src/$name.hepta" src/
done
install -m 400 "$seed/src/pack.hepta" src/legacy.hepta
install -m 400 "$here/pack.hepta" src/
check "$root/examples/hia_bootstrap/selfhost.hepta" 30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35
check "$fp/research.patch" fba40711279c0d1747bfbd95edbd5d74e56a82086bbef300d2a9358327023e5b
cp "$root/examples/hia_bootstrap/selfhost.hepta" stock.hepta
patch --batch --quiet --fuzz=0 -o research.hepta stock.hepta < "$fp/research.patch"
check research.hepta cad66a3b44d4d3c527201ca23e9c6afecd8f0f1d3efe046ddb38cdba0dac6918
sed '1s/ selfhost_exec$/ pipeline_native/' research.hepta > src/fp64.hepta
prefix="$wide/wide.prefix.hepta.inc"
if [[ ! -e "$prefix" ]]; then prefix="$wide/wide.prefix.hepta"; fi
check "$prefix" 4e5267d057d14206a9c93512b3be07b1cc102a27ea51411f6df62e20a1f145be
check "$root/examples/hia_bootstrap/core_admission.hepta" 24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3
sed '1s/ selfhost_exec$/ pipeline_native/' "$prefix" > src/wide.hepta
sed -e '1d' -e '2s/^fn f0(/fn f76(/' "$root/examples/hia_bootstrap/core_admission.hepta" >> src/wide.hepta
sha256sum --quiet --strict --check "$here/sources.sha256"
bash "$here/frame.sh" src > rebuild.bundle
check rebuild.bundle 7047904c6a9949b602e5376f0bc515f2175e8161ee7ac2d48017ec2499f2c3ca

for name in "${modules[@]}"; do
    run initial < "src/$name.hepta" > "objects/$name.raw"
done
sed '1s/ dispatch_packer$/ selfhost_exec/' src/pack.hepta | run initial > pack
check pack ec21af816b58b46ee0f1f822cc9353b0fbd76fbe6d4d2fe352df3242d208b7b3
sed '1s/ native_filter_packer$/ selfhost_exec/' "$root/examples/hia_bootstrap/native_filter_packer.hepta" > filter.hepta
check filter.hepta 325257b818ed07388b10ce6c8832f3c4df4caa22df8f95778ccab83e4500a3c7
run initial < filter.hepta > filter
check filter ac0cc0aa458216801a5f3832f5da18d55352e25c4fb9c74e7ca9a84af07d9518
chmod 500 pack filter
{ printf HIAFLT01; blob objects/linker.raw; } | run filter > link
check link 9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4
chmod 500 link
names=(entry "${modules[@]}")
for i in "${!names[@]}"; do
    {
        printf HIAXKL06
        word "$i"
        if ((i)); then cat "objects/${names[i]}.raw"; fi
    } | run pack > "objects/${names[i]}.o"
done
{
    printf HIALNK01
    word 17; word 9; word 0; printf hia_probe
    for name in "${names[@]}"; do blob "objects/$name.o"; done
} | run link > hia-dispatch
check hia-dispatch 157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e
chmod 500 hia-dispatch
previous=hia-dispatch
for generation in g1 g2 g3; do
    run "$previous" < rebuild.bundle > "$generation"
    cmp hia-dispatch "$generation"
    chmod 500 "$generation"
    previous="$generation"
done
run g3 < "$seed/rebuild.bundle" | cmp - initial
sha256sum hia-dispatch rebuild.bundle g1 g2 g3
