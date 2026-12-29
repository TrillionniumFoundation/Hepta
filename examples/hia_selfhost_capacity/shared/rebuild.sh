#!/bin/bash
# Build a distinct compiler from the pinned wide HIA backend and four local hooks.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 2 ]]; then
    echo 'Usage: bash rebuild.sh WIDE_BUILD NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$2"
cp -- "$1"/{second,entry.hia.inc,expand.hia.inc,frontend.inc,backend.inc,wide.hepta,selfhost.hepta} \
      "$here"/{author.hepta,args.hia.inc,mode.hia.inc,type.hia.inc,root.hia.inc,shared.hia.inc,input.sha256} "$2/"
cd -- "$2"
pin() {
    local actual
    actual=$(sha256sum < "$1")
    [[ ${actual%% *} == "$2" ]] || { echo "unexpected $1" >&2; exit 1; }
}
emit() {
    timeout -k 2 30 env -i PATH= "$1" < "$2" > "$3" 2> diagnostic
    [[ ! -s diagnostic ]]
    pin "$3" "$4"
}
pin input.sha256 d6de5de5983421832d040563b1a6a72b6792e104721ee1d93eb71a9d05d3c2c1
sha256sum --strict --check --status input.sha256
author=548503baa44b5b2294ebaf6fc25f6b826760860e9b4f9e916cb2e62adb8c171c
image=985c475ae14676f75d1083a8b85ab1fe44a62e40deb700f47ad543e7d4c11bc6
chmod 500 second
emit ./second author.hepta author "$author"
chmod 500 author
cat backend.inc {args,mode,type,root}.hia.inc > request
emit ./author request body.inc e96c2bf69b5a0371098f9c783d34ed820585ccea822fa8e72e801a728b18c1b4
cat entry.hia.inc expand.hia.inc body.inc frontend.inc shared.hia.inc > shared.hepta
pin shared.hepta 69235bf309cffbf8e4ca186132e5952c150ae3401ad226de4732d87904faa4ac
emit ./second shared.hepta candidate "$image"
chmod 500 candidate
emit ./candidate shared.hepta successor "$image"
chmod 500 successor
emit ./successor shared.hepta third "$image"
cmp candidate successor
cmp candidate third
emit ./successor author.hepta reauthor "$author"
emit ./successor wide.hepta recovered 34c20c3745ac26b636b7bebbee3e528009af1b8a3736f6595298d5a7c2837c7c
cmp second recovered
emit ./successor selfhost.hepta B3.flat b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
sha256sum --strict --check --status input.sha256
sha256sum author candidate successor third recovered B3.flat
