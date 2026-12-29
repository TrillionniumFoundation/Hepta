#!/bin/bash
# Rebuild a fixed Linux x86-64 HIA compiler and exercise the locked source set.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -sm) != 'Linux x86_64' ]]; then
    echo 'Usage: bash text_chain.sh SOURCE_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
root=$(cd -P -- "$1" && pwd)
mkdir -m 700 -- "$2"
out=$(cd -P -- "$2" && pwd)
cd -P -- "$out"
mkdir driver inputs
cp -- "$here"/{inputs-586.sha256,products.plan,seed_x64.sh,replay_586.sh} driver/
(
    cd driver
    sha256sum --check --strict <<'EOF'
fff6abdccb516749cbee9599eda16cf150335623e9e02713c0121470f0aa274e  inputs-586.sha256
49c66f375deb96beb5d33ca37244558ac6984b31540d697300b16363d3e7effc  products.plan
0fcde695caaf4a6c9a9033732f7cdb465537190becfb3a1524229557796fe2c8  seed_x64.sh
4b713ca081e09a2af3d9f12959e354771694a76ddb8269ff76ec221d3d923f5d  replay_586.sh
EOF
)
# Copy only the listed inputs. Drop executable bits including on scripts.
cut -c67- driver/inputs-586.sha256 >paths
[[ $(wc -l <paths) == 949 ]]
(cd "$root" && xargs -r cp --parents --target-directory="$out/inputs" -- <"$out/paths")
find inputs -type f -exec chmod 600 {} +
verify_inputs() {
    (cd inputs && sha256sum --strict --quiet --check ../driver/inputs-586.sha256)
    find inputs -type f -printf '%P\n' | sort | cmp - paths
}
verify_inputs
echo "seed" >&2
env -i /bin/bash driver/seed_x64.sh inputs seed >seed.log
echo "bootstrap" >&2
cap=inputs/examples/hia_selfhost_capacity/frames
env -i PATH=/usr/bin:/bin LC_ALL=C /bin/bash "$cap/bootstrap.sh" seed/c3 rebuild >bootstrap.log 2>stages || {
    tail -20 stages >&2
    exit 1
}
cmp "$cap/bootstrap.log" bootstrap.log
[[ $(grep -c '^Building ' stages) == 35 ]]
echo "replay" >&2
env -i /bin/bash driver/replay_586.sh inputs rebuild/frames/second/compiler replay >replay.log
cmp rebuild/frames/second/compiler replay/compiler
verify_inputs
sha256sum driver/* seed/c[0-3] seed.log bootstrap.log stages \
    rebuild/frames/second/{compiler,wide} replay/{sources.sha256,receipts,refused} replay.log >chain.sha256
sha256sum --check --strict --quiet chain.sha256
cat seed.log
cat stages
cat bootstrap.log replay.log
sha256sum chain.sha256
