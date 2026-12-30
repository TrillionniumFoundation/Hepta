#!/bin/bash
# Reproduce one offline Linux x86-64 kit using the adjacent source builds.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 4 && $# != 5 ]]; then
    echo 'usage: build.sh HEPTA G3_COMPILER HIA_ALL NEW_DIR [SIBLING_EXPERIMENTS]' >&2
    exit 64
fi
here=$(dirname -- "$(realpath -e -- "$0")")
root=$(realpath -e -- "$1")
seed=$(realpath -e -- "$2")
all=$(realpath -e -- "$3")
source_root=$(realpath -e -- "$root/experiments")
if [[ $# == 5 ]]; then source_root=$(realpath -e -- "$5"); fi
mkdir -m 700 -- "$4"
work=$(realpath -e -- "$4")
cd -- "$work"
mkdir -m 700 -- pending pending/libexec pending/examples
(
  cd -- "$source_root"
  sha256sum --check --quiet --strict <<'PINS'
ec2164c8f6fae2821b6e356e622e3a6d830cc0ce35f8e7ef900521b0ef3399bf  hia_portable_buffer/build.sh
444cc5cfbfc41db8eed2172daabf039c8219cd6eded14c52412263d79ec16251  hia_portable_flow/build.sh
830ad66ed2d7a5a79f50959d0e0c07952b0ec626790bef54db7df47d1a7f3447  hia_portable_mutable/build.sh
PINS
)
scalar="$root/experiments/hia_portable_assembly"
bash "$scalar/install.sh" "$seed" "$work/scalar" > scalar.log
install -m 500 scalar/bin/{elf,assembly,command} pending/libexec/
for p in flow buffer mutable; do
    bash "$source_root/hia_portable_$p/build.sh" "$root" "$all" "$work/$p"
    install -m 500 "$p/$p" pending/libexec/
done
cmp flow/frontend buffer/frontend
cmp flow/frontend mutable/frontend
install -m 500 flow/frontend pending/libexec/
install -m 500 "$here/hia-portable" pending/
install -m 400 "$here/README.md" pending/
install -m 400 "$scalar/example.hepta" pending/examples/scalar.hepta
install -m 400 "$source_root/hia_portable_flow/loop.hepta" pending/examples/flow.hepta
install -m 400 "$source_root/hia_portable_buffer/sum.hepta" pending/examples/buffer.hepta
install -m 400 "$source_root/hia_portable_mutable/slice.hepta" pending/examples/mutable.hepta
install -m 400 "$here/"{caller.c,start.S,CMakeLists.txt} pending/examples/
install -m 500 "$here/examples.sh" pending/
pending/hia-portable --verify
pending/hia-portable --describe > pending/profiles.json
chmod 400 pending/profiles.json
(
    cd pending
    sha256sum hia-portable README.md profiles.json examples.sh libexec/* examples/* > SHA256SUMS
    chmod 400 SHA256SUMS
    sha256sum --check --strict --quiet SHA256SUMS
)
mv pending hia-portable-kit
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner --format=ustar \
    -cf - hia-portable-kit | gzip -n -9 > hia-portable-kit-linux-x86_64.tar.gz
sha256sum hia-portable-kit-linux-x86_64.tar.gz > hia-portable-kit-linux-x86_64.tar.gz.sha256
cat hia-portable-kit-linux-x86_64.tar.gz.sha256
