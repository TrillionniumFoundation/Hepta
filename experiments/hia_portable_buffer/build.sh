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
cp -- "$here/"{buffer.hepta.inc,offset.patch,hia-buffer} .
sha256sum --check --strict --quiet <<'PINS'
21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc  hia-all
645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e  assembly_core_frontend.hepta
24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3  core_admission.hepta
134dbdc1e4c6fdc314abd2e6d94e46fe0f956292a89f9333e552fa2e2c091b2b  offset.patch
beb9f36b1df09ed7ba56a3937619da36bb7fedcc3345729858275be3aa1d9e48  buffer.hepta.inc
PINS
sed '1s/assembly_core_frontend/selfhost_exec/' assembly_core_frontend.hepta > frontend.hepta
patch --batch --fuzz=0 --silent -o core.hepta core_admission.hepta < offset.patch
{ cat buffer.hepta.inc; sed '1d; 2s/fn f0(/fn f76(/' core.hepta; } > buffer.hepta
sha256sum --check --strict --quiet <<'PINS'
01f207047541f9b9b91abdcc29fc34c67721fa2a9621d9d1fee8e6d87dec7e30  frontend.hepta
5633d92c2d11496b495e67a68ccd94a5a284989184b55c8f089d2089f4e71e38  buffer.hepta
PINS
chmod 500 hia-all
for part in frontend buffer; do
    timeout 90 env -i PATH='' ./hia-all < "$part.hepta" > "$part"
done
sha256sum --check --strict --quiet <<'PINS'
f9168f18f9f78a233fec648178f4a9d151c4ee6f8a5b52514c19ebab46597078  frontend
cf45fb70ec6286864d6ab8016eb1a8dbafe83345c3537184d48964ce2461f8fe  buffer
PINS
chmod 500 hia-buffer frontend buffer
