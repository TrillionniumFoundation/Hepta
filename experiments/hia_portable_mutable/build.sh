#!/bin/bash
# Trusted Hepta checkout, hia-all seed, new private output directory.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 && $(uname -s) == Linux && $(uname -m) == x86_64 ]] || exit 64
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
root=$(realpath -e -- "$1")
seed=$(realpath -e -- "$2")
mkdir -- "$3"
cd -- "$3"
cp -- "$seed" hia-all
cp -- "$root/examples/hia_bootstrap/"{assembly_core_frontend,core_admission}.hepta .
cp -- "$here/"{mutable.hepta.inc,offset.patch,hia-mutable} .
sha256sum --check --strict --quiet <<'PINS'
21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc  hia-all
645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e  assembly_core_frontend.hepta
24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3  core_admission.hepta
134dbdc1e4c6fdc314abd2e6d94e46fe0f956292a89f9333e552fa2e2c091b2b  offset.patch
cae5b46f572f23a97db1369e3ab9de078eac979fccf753639312a22dd8518a3c  mutable.hepta.inc
PINS
sed '1s/assembly_core_frontend/selfhost_exec/' assembly_core_frontend.hepta > frontend.hepta
patch --batch --fuzz=0 --silent -o core.hepta core_admission.hepta < offset.patch
{ cat mutable.hepta.inc; sed '1d; 2s/fn f0(/fn f76(/' core.hepta; } > mutable.hepta
sha256sum --check --strict --quiet <<'PINS'
01f207047541f9b9b91abdcc29fc34c67721fa2a9621d9d1fee8e6d87dec7e30  frontend.hepta
b0063ab5640df321bcc2fec303722eb5bdb73e0b8dda7dae314b94be84fe55d4  mutable.hepta
PINS
chmod 500 hia-all
for part in frontend mutable; do
    timeout 90 env -i PATH='' ./hia-all < "$part.hepta" > "$part"
done
sha256sum --check --strict --quiet <<'PINS'
f9168f18f9f78a233fec648178f4a9d151c4ee6f8a5b52514c19ebab46597078  frontend
363c426a73ce2b5dcb71de9a38c12b3826c110afc4b6cc3985bd67a9845c05bc  mutable
PINS
chmod 500 hia-mutable frontend mutable
