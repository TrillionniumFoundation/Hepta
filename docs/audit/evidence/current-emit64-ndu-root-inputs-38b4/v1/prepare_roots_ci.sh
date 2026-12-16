#!/bin/sh
# Declaration only: call the external data reader before the product observer.
# Argument 1: the externally supplied, source-pinned prepare_roots.py.
# Argument 2: an externally supplied checkout of custody commit 4b934c1e400d4e7561d0cff6ba1c7bb64623843b.
# This shell does not fetch inputs or invoke any of the seven prepared roots.
set -eu
if [ "$#" -ne 2 ]; then
    echo 'usage: prepare_roots_ci.sh ABSOLUTE_READER_PATH ABSOLUTE_PUBLIC_CUSTODY_CHECKOUT' >&2
    exit 2
fi
exec /usr/bin/python3 -B "$1" \
    --public-checkout "$2" \
    --output /home/runner/work/_temp/hia-current-emit64-ndu-38b4-v1
