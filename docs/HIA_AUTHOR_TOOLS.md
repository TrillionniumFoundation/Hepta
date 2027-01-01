# Assembly source locations and C declarations

These standalone tools run from the repository root. They use the existing HIA verifier and direct Linux x86-64 backend.

## Find the source behind a semantic diagnostic

Pass the digest of the exact assembly bytes that produced the diagnostic.

```sh
src=examples/hia_bootstrap/bytesum.hepta
digest=$(sha256sum "$src" | cut -d' ' -f1)
python -m tools.hia_source_locations "$src" --expected-sha256 "$digest"
```

For an accepted program the status is `accepted`. For a rejected program the JSON contains the original diagnostic. A unique location has status `located` and a `primary` range. For example, a second definition of the same SSA value in a block can point to the new definition, with the first in `related`. An ambiguous or unsupported diagnostic returns `unknown` and may still identify related ranges. A changed source returns `stale` and exit status 2. The command reports the checker result in JSON; use its status field to distinguish accepted and rejected inputs.

The checker diagnostic may already include a source-bound span and Core context. The optional projection preserves that complete diagnostic. Its advisory primary range follows the standalone tool’s own supported cases, so an ambiguous supplement can remain `unknown` while the checker supplies an exact structural location.

Lines and UTF-8 byte columns are one-based. Absolute byte offsets are zero-based and half-open. CRLF contributes two bytes to the offset of the next line. Keep the original bytes when applying ranges.

When the caller already has the original v1 diagnostic, add `--format compact` for its location supplement. The first line contains the status and full source SHA-256. Each subsequent line gives the role, line, column and byte range of one location. The default JSON output includes the original diagnostic.

## Call a HIA object from C

Build the header and object from the same source, target and export settings. This example uses the scalar export `increment` and the repository's `hia` command (install with `python -m pip install .`).

```sh
work=$(mktemp -d)
src=examples/hia_program/counter.hepta
python -m tools.hia_c_header --source "$src" --output "$work/counter.h"
hia build "$src" -o "$work/counter.o"
cat > "$work/caller.c" <<'C'
#include "counter.h"
int main(void) {
    return increment(41) == 42 ? 0 : 1;
}
C
cc -std=c11 "$work/caller.c" "$work/counter.o" -o "$work/caller"
"$work/caller"
```

Borrowed functions require an explicit name and maximum byte extent. To inspect an existing one:

```sh
python -m tools.hia_c_header --source examples/hia_safe_core/guarded_update.core.hepta \
  --borrowed update_byte=4096 --format json
```

The JSON includes the actual export names, parameter order and C types, the Core and object hashes, and each declared bound. Each borrowed parameter expands to a pointer and a 64-bit byte length. A read-only borrow uses a pointer to const bytes. For these exports the high 32 bits of the returned word carry ABI status and the low 32 bits carry the Core result on success. The scalar profile uses ordinary scalar returns. Give the same explicit borrowed exports to the direct backend when building the object or shared library. The generator can write to stdout or publish a new file.

Run the independent executable controls with `python -m unittest -v tests.test_hia_source_locations tests.test_hia_compact_locations tests.test_hia_c_header` on Linux x86-64 with GNU ld, GCC and Clang.
