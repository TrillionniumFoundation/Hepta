#!/bin/sh
# Inputs X A Q are the pinned assemblers from the compact kit and QEMU.
set -eu
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[ "$#" = 5 ] || { echo "Usage: sh rebuild.sh X A Q SCALAR_REFERENCE NEW_DIRECTORY" >&2; exit 64; }
D=$(dirname "$(realpath -e "$0")")
H="$D/../../examples/hia_bootstrap/sha256.hepta"
L="$D/../hia_multi_leaf/native/link.hepta"
X=$(realpath -e "$1")
A=$(realpath -e "$2")
Q=$(realpath -e "$3")
R=$(realpath -e "$4")
mkdir -m 700 "$5"
cd "$5"
pin() {
    actual=$(sha256sum < "$1")
    [ "${actual%% *}" = "$2" ] || { echo "unexpected $1" >&2; exit 1; }
}
pin "$X" f53305e5a323337b8cd9c845fde25efbc2f52c1b7e30e831cd88f32004323a7a
pin "$A" 29f8b4f5f01389a04e46b16574b7ea658f2dd979c30404571740a00b7bf41f27
pin "$Q" 73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943
pin "$H" 93e97ac37f91fea4e0fa927f1af3b197bff31fb5f8edd2bfd4e70566fdc23c80
pin "$L" 5479b1ed8cc0669446bdada53603a9123b1cae0bd40542de6e97d57753ee6418
pin "$R" 84d11836231c5d07eed4fb1ccd029e48d4c9b8d7981f9503511b8b7626b637ae
{ cat "$D/scalar.hia.inc"; tail -n +2 "$H"; } > scalar.hepta
{ cat "$D/shared.hia.inc"; sed -n '/^fn header(/,/^fn buckets(/{ /^fn buckets(/!p; }; /^fn dynamic(/,$p' "$L"; tail -n +2 "$H"; } > shared.hepta
pin scalar.hepta 33182fd3f65428dd3e1f499ddfa286021a5871e432fc5e071893588450b8abd1
pin shared.hepta 00b4ea16c98b89cd447b4d18fd90cb6babbc0215baa5304e1d1697c92d439e32
for i in scalar shared; do
    "$X" < "$i.hepta" > "$i-x"
    "$Q" "$A" < "$i.hepta" > "$i-a"
done
pin scalar-x 0ba9371db59f1399847aa1e3ec7003b826a905c0a9efba51162e180dd645a215
pin scalar-a a17dc1a402558762cb081f0daf386f148d67d77553cd4f03403feca4180a2183
pin shared-x 2a70005a614f80bab411a60d7c41a6bd5e4e9dcf07c4ecdc0c99eb7c21c874ea
pin shared-a cb29df2198921aba18e9a2900c02be5b7f59f9e19502ccaf4929cc60673e713b
chmod 500 scalar-x scalar-a shared-x shared-a
env -i PATH= ./scalar-x < "$R" > scalar.o
env -i PATH= "$Q" ./scalar-a < "$R" > cross.o
cmp scalar.o cross.o
pin scalar.o bc35433be291ba8120807b6f71c2a7425cd90388898541da57ad2888c8e36cdb
env -i PATH= ./shared-x < scalar.o > scalar.so
env -i PATH= "$Q" ./shared-a < cross.o > cross.so
cmp scalar.so cross.so
pin scalar.so ecc17a5a278ea7808fa752102b541143c9163a59000276646e2adb786761a282
sha256sum scalar.o scalar.so
