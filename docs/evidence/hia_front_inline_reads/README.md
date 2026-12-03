# Independent frontend fixed-read call inlining

This is an unadopted component candidate. Its native component and finite
four-request comparison have passed at the exact source recorded below.
Complete cold, release, installation and loaded application qualification remain
separate requirements.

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

## Actual component and fixed packet observations

The exact tested source is `1a2a8ebdeebcafb78d307c1a484fec11265f2fda`, tree
`337bbc1fe80db852d1c1021d2176f846b2eb4308`.
[Run 47156471461](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47156471461)
passed all six source controls, 92 native construction calls and 4,756 native
boundary comparisons. Both variants returned in 949 cases and raised the
expected bounds trap in 1,429 cases. The complete 330-member, 13,328,100-byte
artifact has SHA-256
`015532f02b70a3b14bb161bb66b534f36d7c05e9d05ceae430eca7bb098a780e`.
The independent reader checked every construction input, output, image and
all 4,756 complete shared allocation observations. The original images were
reproduced exactly before either new product passed.

Four complete original requests were frozen from the preceding failed cold
artifact before any candidate execution or timing. Within each declared
phase/image pair, selection used the largest complete input and the earliest
record index on ties. Selection did not use timing. Sixteen mapped controls
bracketed 64 ordinary calls in sixteen fixed ABBA blocks, with four rotated
rounds. All calls used the same bytes, argv, environment, resource limits,
private CPU affinity and fixed ELF load base. The mapped controls compared
every loaded ELF byte at the exec and exit stops; timing calls were untraced.

| Fixed request | Four block speed ratios, original/current | Median ratio |
| --- | --- | ---: |
| Assembly capacity | 1.542178, 1.549350, 1.555948, 1.549577 | 1.549463 |
| Assembly Core | 1.403289, 1.392476, 1.372191, 1.360477 | 1.382333 |
| Projector capacity | 1.352497, 1.352625, 1.326327, 1.292091 | 1.339412 |
| Projector exports | 1.310100, 1.379214, 1.361841, 1.068827 | 1.335971 |

The one registered campaign completed naturally in 34.108410267 seconds of
the original 240+3 budget. Every complete output matched the frozen output.
All 80 child processes were distinct and reaped, ECHILD was observed, and the
original affinity was restored. The independent readback consumed all 322
retained files, 73,177,742 bytes, and recomputed all 64 values and aggregates.
`real-packet-abba.json` retains every block and exact value. These finite ratios
are not a prediction or qualification of the complete cold wall time.

The initial remote artifact-download preparation failed with HTTP 403 before
any HIA execution. Its failure is retained. The exact product bytes and reports
were then transferred from the independently verified local public CI artifact;
the campaign was not rerun or selected from multiple timing trials.

### Reproduce the frozen comparison

Use a clean checkout of the exact tested source, the original component artifact
15750973357 from run 47156471461, and the original failed cold artifact
15748806862 from run 47146624235. The latter must have 373,692,481 bytes and
SHA-256 `400eb55b31f3e547c7c8600c57a468aa6bcdd858e39d433cf59680f7f88b61bb`.
Recover the fixed requests with `tools/recover_hia_front_inline_packets.py`,
passing that archive, an empty output directory, this directory's
`real-packet-capture.json`, and `tools/hia_front_inline_journal_reader.py`.
Recovery independently decodes all three complete original phase journals,
verifies the selection, every original receipt and all input/output bytes,
and records its own zero-execution recovery result. The copied `CAPTURE.json`
is explicitly historical frozen input metadata.

Pass the exact checkout, recovered packet directory, qualified artifact product
directory and `tools/hia_front_inline_mapping_observer.py` to
`tools/qualify_hia_front_inline_packets.py`. The product directory contains
the exact `CONSTRUCTION.json`, `QUALIFICATION.json` and four images under
`products/`; no rebuilt receipt may be substituted for the frozen one. A new
output directory is mandatory. The runner retains all failures and all values;
it cannot grant whole-cold adoption. The specific completed observation and its
independent readback remain bound by the complete plan/report hashes above.
