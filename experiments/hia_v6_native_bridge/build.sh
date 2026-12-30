#!/bin/bash
# Run from a trusted checkout with an existing private G3 compiler and ELF owner.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 3 && ! -e "$3" && ! -L "$3" ]] || exit 64
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
source_dir=$(realpath -e -- "$1/examples/hia_bootstrap")
seeds=$(realpath -e -- "$2")
mkdir -- "$3"
cd -- "$3"
cp -- "$source_dir"/{assembly_core_frontend,core_admission}.hepta .
cp -- "$seeds"/{compiler,elf} .
cp -- "$here"/{gate.hepta.inc,assemble.sh,commands.sha256} .
sha256sum --check --quiet --strict "$here/inputs.sha256"
sed '1s/ assembly_core_frontend$/ selfhost_exec/' assembly_core_frontend.hepta > frontend.hepta
sed '1s/ core_admission$/ selfhost_exec/' core_admission.hepta > admit.hepta
{
    cat gate.hepta.inc
    sed -e '1d' -e 's/^fn f0(/fn f76(/' core_admission.hepta
} > gate.hepta
sha256sum --check --quiet --strict "$here/programs.sha256"
chmod 500 compiler
for tool in frontend gate admit; do
    timeout 20 env -i LC_ALL=C PATH='' ./compiler < "$tool.hepta" > "$tool" 2> "$tool.log"
    [[ ! -s "$tool.log" ]]
done
sha256sum --check --quiet --strict commands.sha256
chmod 500 frontend gate admit elf assemble.sh
