#!/bin/bash
# Build the two status-only HIA validators. No host assembler, compiler or linker.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C
umask 077
[[ $# == 3 || ( $# == 4 && $4 == --controls ) ]] || exit 64
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$1")
seed=$(realpath -e -- "$2")
out=$(realpath -m -- "$3")
[[ "$out/" != "$root/"* && "$out/" != "$here/"* ]] || exit 64
mkdir -m 700 -- "$out"
work=$(mktemp -d "$out/build.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
digest() {
    local sum
    sum=$(sha256sum < "$1")
    printf '%s' "${sum%% *}"
}
check() {
    [[ $(digest "$1") == "$2" ]] || { echo "Unexpected digest of $1" >&2; exit 1; }
}
run() {
    timeout 90 env -i LC_ALL=C PATH='' TMPDIR="$work" "$@" 2> log
    [[ ! -s log ]]
}
cp "$root"/experiments/hia_wide_direct/wide.hepta .
cp "$root"/examples/hia_bootstrap/core_admission.hepta .
cp "$here"/state{4,8}.patch .
check wide.hepta 824353e704e0958f0202f07780858cfcf25e6f2e10d76a104cc44681658b9ace
check core_admission.hepta 24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3
check state4.patch 4a4a5cc5cb6acb7a0e14f6d82aabfcd48e4d2bdb3d93fe16baa35148d2cde33c
check state8.patch 9ecf7c8bda193f7e41a58cc180e7043bdb34a222987c6ed0622e8bbd9c6e0cee
patch --batch --fuzz=0 -s -o gate4.hepta wide.hepta < state4.patch
patch --batch --fuzz=0 -s -o gate8.hepta gate4.hepta < state8.patch
check gate4.hepta 1d41a0962f75e74baa85f43556d5025d43dc4d27fd6366410f51317532a4b566
check gate8.hepta d74dbba08047b30a757e68c342defaf0c8e6b6fdcaf51956b9018fe3b8bcec96
sed '1s/ core_admission$/ selfhost_exec/' core_admission.hepta > admit.hepta
check admit.hepta bee7d5af9d44cde68be2201f49f18f4fec8e62906ad24b120e2c9bfaac7db7dd
case "$(digest "$seed")" in
    763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60)
        install -m 500 "$seed" compiler
        check compiler 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
        cp "$root"/experiments/hia_wide_direct/shim.hepta .
        check shim.hepta 07f3e90b90fbf65431038b109bf10eb24a9bee8a7e40a1a5ad1cbdbf20fab115
        run ./compiler < shim.hepta > shim
        check shim 25a653359c875911ae311ac1d58ea08ba1acf3ffda9e1b0663b0d0aef17e44d6
        chmod 500 shim
        executable=(./shim)
        flat=(./compiler)
        if [[ $# == 4 ]]; then run ./compiler < admit.hepta > baseline; fi
        ;;
    f7cf410f37e742b1597c956464b2ee1c65693f922b8a02d30afa981e5db09c74)
        installed=$(dirname "$seed")
        check "$installed/commands.sha256" 79d13246c5427d28287f90e875a3dfa1304964f620b377e202b97846a2335e02
        (cd "$installed" && sha256sum --check --strict --quiet commands.sha256)
        executable=("$seed" exec-wide)
        flat=("$seed" flat)
        if [[ $# == 4 ]]; then cp "$installed/admit" baseline; fi
        ;;
    *) echo "Unregistered HIA seed or launcher" >&2; exit 1 ;;
esac
run "${flat[@]}" < core_admission.hepta > reference.flat
check reference.flat f4141e33a2d7016cbe839b712999924b01b4784e8701b716592a5ff0e6a780ea
mkdir pending
for size in 4 8; do
    run "${executable[@]}" < "gate$size.hepta" > emitter
    if [[ $size == 4 ]]; then
        check emitter 71a5b3c75ba28914c7df7173b359585d48f5f99439255a449e8a7ded464f7e9c
    else
        check emitter 1b5a175b48719f5eeff211edf71b63904f0bcf817370f877beb7bf3c3582a413
    fi
    chmod 500 emitter
    run ./emitter < admit.hepta > "pending/admit$size"
    cmp -i 542:0 "pending/admit$size" reference.flat
    rm -- emitter
done
cp "$here/commands.sha256" pending/
(cd pending && sha256sum --check --strict --quiet commands.sha256)
chmod 500 pending/admit{4,8}
chmod 400 pending/commands.sha256
if [[ $# == 4 ]]; then
    # Additional test-only controls. The upstream large packer never becomes a fallback.
    check baseline b839d068e905c0eb0caf3e67e9a8172d15017057fbeb90c792bd0bae77f141e4
    run "${executable[@]}" < admit.hepta > baseline3
    check baseline3 da0ec26c1e41ae96a550ac1db18a1d9e0aa8e43ecaefb949bcd1ddea6ec90e2c
    cp "$root"/examples/hia_bootstrap/core_admission_cli_packer.hepta .
    check core_admission_cli_packer.hepta ba385bd1beb49c9067a39ab4bd24c247f387ea743d6658a35c676ff81c6cf747
    sed '1s/ core_admission_cli_packer$/ selfhost_exec/' core_admission_cli_packer.hepta > p.hepta
    check p.hepta d8602e278ce1a9224abb4042d3083d73503c1e8123dcb3f69d7aa0467f129f36
    run "${executable[@]}" < p.hepta > packer
    check packer 0eb8e76fd82a214e0f159a71ea189f0922821b72725064b62c33f5e626f3454d
    chmod 500 packer
    # HIACV001 and the fixed length of the independently compiled admission body.
    { printf 'HIACV001\x5c\xe1\x07\0\0\0\0\0'; cat reference.flat; } | run ./packer > oracle
    check oracle 1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b
    mkdir "$out/validation"
    install -m 500 baseline baseline3 oracle "$out/validation/"
    install -m 400 reference.flat "$out/validation/"
fi
mv -T pending "$out/bin"
