#!/bin/bash
# Build an opt-in HIA-to-ELF command. Only pinned native HIA tools assemble code.
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/bin
umask 077
[[ $# == 3 || ( $# == 4 && $4 == --controls ) ]] || exit 64
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$1")
seed=$(realpath -e -- "$2")
out=$(realpath -m -- "$3")
[[ "$out/" != "$root/"* && "$out/" != "$here/"* ]] || exit 64
mkdir -m 700 -- "$out"
work=$(mktemp -d "$out/build.XXXXXX")
trap 'rm -rf -- "$work"' EXIT
cd "$work"

check() {
    local sum
    sum=$(sha256sum < "$1")
    [[ "${sum%% *}" == "$2" ]] || { echo "Unexpected digest of $1" >&2; exit 1; }
}
run() {
    timeout 90 env -i LC_ALL=C PATH='' "$@" 2>log
    [[ ! -s log ]]
}

install -m 500 "$seed" seed
case "$(sha256sum < seed | cut -d' ' -f1)" in
    21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc|\
    4cc7618f19d810c6c7693d06bf2044a23f905d463a0c622206fc073f0f5883d2) ;;
    *) echo "Unexpected seed" >&2; exit 1 ;;
esac
cp "$root"/examples/hia_bootstrap/{assembly_core_frontend,core_admission}.hepta .
cp "$root"/experiments/hia_wide_direct/wide.hepta .
cp "$here"/wide.prefix.hepta.inc .
check assembly_core_frontend.hepta 645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e
check core_admission.hepta 24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3
check wide.hepta 824353e704e0958f0202f07780858cfcf25e6f2e10d76a104cc44681658b9ace
check wide.prefix.hepta.inc 4e5267d057d14206a9c93512b3be07b1cc102a27ea51411f6df62e20a1f145be

# Only change the mapping and buffer sizes from the first two hunks of
# hia_core_admit_wide/state{4,8}.patch. Preserve the normal output loop.
sed -e 's/13402800451997335345/13403011558229868337/' \
    -e 's/10278841578688512/10278841578717184/' \
    -e 's/3458765309480017920/9223372832514281472/' wide.hepta > layout.hepta
check layout.hepta af509ce9032a5ac62368384472ddf29e31e46ca3ca56e581c7ad15282dd465bb
run ./seed < layout.hepta > producer
check producer fc6568afb5680530500a43906b78e7f55b59a16d470e3387f6dbce14fff6d97f
chmod 500 producer

sed '1s/ assembly_core_frontend$/ selfhost_exec/' assembly_core_frontend.hepta > front.hepta
cat wide.prefix.hepta.inc > complete.hepta
sed -e '1d' -e '2s/^fn f0(/fn f76(/' core_admission.hepta >> complete.hepta
check complete.hepta 3fe5569b071ee3ca5804b8eea3f78ff6821dc839bce57705d5cf3c7837c821b9
mkdir pending
run ./seed < front.hepta > pending/frontend
run ./producer < complete.hepta > pending/backend
check pending/frontend f9168f18f9f78a233fec648178f4a9d151c4ee6f8a5b52514c19ebab46597078
check pending/backend e923a4cf2d38b499fae4d7e186940d66882d7358027f44a8ed60b36828898804
install -m 500 "$here/hia-wide" pending/
check pending/hia-wide 4151b1487beb22adf1d60f7c8ffef287604b605aa4c800e3a73c42063b1acb86
chmod 500 pending/{frontend,backend}
if [[ $# == 4 ]]; then
    sed '1s/ core_admission$/ selfhost_exec/' core_admission.hepta > admit.hepta
    run ./seed < admit.hepta > original
    check original da0ec26c1e41ae96a550ac1db18a1d9e0aa8e43ecaefb949bcd1ddea6ec90e2c
    run ./producer < admit.hepta > expanded
    check expanded 4ef57177e998334c51c1287415cc8be680f4ca0453e052344aae006eb99363df
    chmod 500 original expanded
    cmp -i 542:542 original expanded
    mkdir "$out/control"
    mv original expanded complete.hepta "$out/control/"
fi
mv -T pending "$out/bin"
