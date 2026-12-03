# Explicit inline-read frontend cold caller

This candidate composes the guarded reference VM source from
`a94cc53d159580a4fa51430216e2ebe0ff5e5ecc` with the independently qualified
frontend source from `1a2a8ebdeebcafb78d307c1a484fec11265f2fda`.
It has not inherited a whole-cold, release or installation pass from either
component. The preceding current cold candidate actually exceeded its original
180-second work budget; that failure remains recorded.

## Exact scope

The original 57 root records, all 60 phase records and all 479,882 qualification
nodes remain unchanged. The separate bundle appends root 57
`inline_read_assembly` and root 58 `inline_read_projector`. Exactly 52 assembly
aliases change from root 53 to 57, and exactly 52 projector aliases change from
root 54 to 58. Every other binding is retained. The full inverse restores the
complete fixed 57-root bundle, then the preceding inverses restore the fixed
55-root and 53-root domains.

The new bundle is 307,168 bytes, SHA-256
`6037e27f40f221cd952802324c1ac6bcb8a6c141ffc2837896db939b76b5b8ee`.
The preceding 306,400-byte bundle remains intact at
`examples/hia_bootstrap/cold_reference_word/cold_bundle_recipe.hiadat` with
SHA-256 `75136eddc4984f63914586081a548d8fabff77b8d4637be0eff04ac013dc63dd`.

The native source authority adds exactly nine paths: the eight already qualified
frontend modules and the separate bundle. Removing those paths restores the
entire original 1,901-file authority byte for byte. The current authority has
1,910 paths, 115,084 bytes and SHA-256
`cb7803f4e2c806124d08b2d45ea611335883798bcd32f108db283ffc1db61e88`.
Both unchanged frontend inputs remain declared in the original authority.

## Original construction and custody remain enforced

The construction retains seven stages. After every prior operation in stage
index three, ten complete frontend modules are projected and emitted through
the freshly rebuilt cold backend, and two complete products are packed and
published. Every prior plan node and publication is retained. The other six
plans are byte-identical; the one descriptor input selects the separate bundle.
The modified stage has 26 imports, below the unchanged maximum of 64.

The original cold author, guarded VM author, preparation caller, source capture
tools and prior tests are unchanged. The explicit preparation caller authenticates
the complete prior file, derives its main function into a private namespace,
and requires both `--reference-vm-profile guarded-word-v1` and
`--frontend-profile inline-read-v1`. Its complete AST inverse recovers the old
function; its original budgets, validations and native contract producer remain
intact. The independent source capture caller requires `inline-read-1910` and
retains the original complete Git blob and physical descriptor checks.

The retained test bridge changes only authority fixture reads in a private
caller scope. It restores the complete 1,901-file and 1,898-file fixtures and
verifies the inverse of each full test module. Every original test method and
fixed pin remains present. New controls reject changed original root/phase
bytes, unexpected aliases, missing or relabeled authority inputs, hidden
physical source modifications and implicit caller selection.

The dedicated workflow reconstructs every root, verifies all four old and four
current VM/frontend image hashes, exports the complete source authority, and
runs all sixty cold phases under the original **180 seconds plus 3 seconds of
cleanup**. Neither a faster component nor a complete B1/B2/B3 alone can satisfy
that gate. Whole release, installation, native Page controls and the public
Agent lifecycle remain later, separately observed requirements.
