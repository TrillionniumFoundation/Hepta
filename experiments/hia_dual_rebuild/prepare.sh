#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 3 ]] || exit 64
D=$(cd -- "$(dirname -- "$0")" && pwd -P)
base=$(realpath -e -- "$1")
cross=$(realpath -e -- "$2")
mkdir -m 700 -- "$3"
cd -- "$3"
mkdir src targets
cp "$cross/filter.hepta" .
cp "$base"/*.hepta src/
mv src/pack.hepta src/prior.hepta
cp "$D/pack.hepta" src/
sed '1s/ selfhost_exec$/ pipeline_native/' "$cross/pack.hepta" >src/cross.hepta
cp "$cross"/{route,frontend,flow,buffer,mutable,win,xreg,areg,wreg,xcheck,acheck,guide,rollback,wbuf,wmut,wback}.hepta targets/
sha256sum --check --strict --quiet "$D/inputs.sha256"
bash "$D/frame.sh" HIABLD03 src >self.bundle
bash "$D/frame.sh" HIACRS04 targets >cross.bundle
sha256sum --strict --quiet -c <<'IDS'
74cde11c274c534895f8c1a79f1c90eb198d899f9977b52746d9bc18e931e19c  self.bundle
56399727f86668ba30a54416ae3684156c793dbca5e60f7ec7c9f1283df286cd  cross.bundle
IDS
sha256sum self.bundle cross.bundle
