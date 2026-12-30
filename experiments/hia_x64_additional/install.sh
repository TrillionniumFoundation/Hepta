#!/bin/bash
# Build in a fresh private directory next to an unchanged unified installation.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 3 ]] || exit 64
here=$(dirname "$(realpath -e -- "$0")")
base=$(realpath -e -- "$1")
wide=$(realpath -e -- "$2")
work=$(realpath -m -- "$3")
mkdir -m 700 -- "$work"
cd "$work"
check() { echo "$2  $1" | sha256sum --check --strict --quiet; }
compile() {
    timeout 60 env -i PATH='' LC_ALL=C "./$1" < "$2.hepta" > "$3"
    check "$3" "$4"
    chmod 500 "$3"
}
cp "$base/unified.hepta" "$base/render.hepta" .
cp "$here/version.hepta" .
check version.hepta 9326add64c79b9ce467eaaf239acae681ef2cc0938a5f99c0256b13e1a8b4261
check unified.hepta 029958a6afaca20f893c6c0909f35704e305c47de9b135f1c1ba514fbe57e02c
check render.hepta bf3d55accd87f072a82dd99674b296153f2925c1db12444f75effa8bd5164be4
patch --batch --fuzz=0 -s -o shared.hepta unified.hepta < "$here/shared.patch"
check shared.hepta 3f137dee15c36a999e1f3815a4a79acb75e882f7265cf393f292d9797e74188f
sed '23s/{"value":1}/{"value":0}/' render.hepta > render-flat.hepta
check render-flat.hepta bce8eb27c22abad8fa9babb59657157f4389b8ac9388f53d0a15a361877a8dc4
mkdir pending
install -m 500 "$base"/bin/{normalize,frontend,gate,admit,render,emit,hia-x64} pending/
(cd pending && sha256sum --check --strict --quiet "$here/../hia_unified_x64/commands.sha256")
pin=e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77
compile pending/emit shared b1 "$pin"
compile b1 shared b2 "$pin"
compile b2 shared emit "$pin"
cmp b1 b2
cmp b2 emit
install -m 500 emit pending/emit
install -m 500 "$wide" pending/admit4
install -m 500 "$here/hia-json-core" pending/
compile emit version pending/version 11f5f48335a5e9c99dbccd80e909dddd7eb1c412a0680bee94fa44e18b830e3e
compile emit render-flat pending/render-flat 32694d991dc147858e5d513b059e32ac4d5023bd9bc294f30cffce3a69d8e46f
sed "s/^[a-f0-9]*  emit$/$pin  emit/" "$here/../hia_unified_x64/commands.sha256" > commands.sha256
install -m 400 commands.sha256 "$here/extra.sha256" pending/
(cd pending && sha256sum --check --strict --quiet commands.sha256 && sha256sum --check --strict --quiet extra.sha256)
mv pending bin
