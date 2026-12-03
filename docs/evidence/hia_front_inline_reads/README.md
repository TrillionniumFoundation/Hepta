# Independent frontend fixed-read call inlining

This is an unadopted component candidate. It does not claim a complete cold,
release, installation, loaded application, or performance pass.

The preceding guarded-reference-VM candidate is commit
`a94cc53d159580a4fa51430216e2ebe0ff5e5ecc`. Its actual current cold campaign
[run 47146624235](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47146624235)
completed its original seven-stage construction and reproduced all four complete
original/current VM images, but then exceeded the unchanged native cold work
budget. The original 180-second work and 3-second cleanup limits remain in force.
This failure is retained; it is not a qualification for the new frontend.

The complete failed artifact has 28 cold journals, 26 complete phase journals,
and 25 fully sealed phase archives. A 26th physical archive is only a prefix of
`original-scalar-casts` and is not counted as sealed. `modified-names` has
19,100 of 19,314 complete records and `original-names` has 18,233 of 19,314;
32 phase journals are absent. The new reference VM images were actually called
1,513 and 12 times. B1, B2 and B3 are present and have the complete original
641,344-byte SHA-256
`acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.

Among completed child calls in that campaign, the unchanged assembly frontend
accounts for 78.614562440 seconds across 1,591 calls, the observer for
64.323087692 seconds across 2,209 calls, and the projector for 15.888293824
seconds across 1,285 calls. These concurrent child-duration sums are not wall
time. They do not establish a cross-machine performance comparison.

## Change and proof boundary

Eight separately named HIA source modules inline 876 calls to completely pinned
fixed-eight-byte getter functions. Two frontend inputs have no matching calls
and retain their original selection. Every original module and every original
getter body remains byte-for-byte present. The two old frontend ELFs must be
independently rebuilt and match their complete historical hashes before the
new products can pass construction.

Each original getter already uses a checked `buffer.load.u64.le` for every
returning input. Outside that domain, the read-only fallback must trap before
eight bytes have been read. In particular, wraparound cannot avoid the bounds
failure: an index sequence would have to read `UINT64_MAX` before it wraps,
and a buffer length cannot exceed that index. The candidate preserves checked
word access, argument evaluation order, all helper definitions and the entire
surrounding Core. A complete inverse verifies and removes only the new cast/load
pairs and reconstructs each exact original program. Stores and their partial
writes, variable-width reads, shifts, diagnostics and all admission limits are
unchanged.

The native component workflow uses the four unchanged native construction
roots, 30 seconds per native call, and separate fixed 240+3 second construction
and boundary gates. The boundary inventory retains all 2,378 original pure-read
case shapes: three layouts including aliases, every one of the three views
shortened through lengths zero to 24, wrap indices, and deterministic random
cases. Both images execute each case, for 4,756 calls. The full 512-byte shared
allocation, returns, bounds traps, complete RX image bytes, and child cleanup
must agree with an independent expectation.

The first source-control attempt reported five passes and one failure: the
hand-added aggregate was 976, while the unchanged per-module fixed counts sum
to 876. The aggregate assertion was corrected. No target call, source input,
inverse condition, native case or budget was removed.
