# Native live heap arena bridge

`heap_native_live_arena.hepta` implements the representation bridge after the
unchanged native live heap kernel returns. Its development author is
`tools/generate_hia_heap_native_live_arena.py`. The shipped implementation is
HIA source and its native image; the Python author and qualification driver
are development inputs.

## Fixed private composition

The enclosing mechanical owner uses private role **78**. This role number is
not a function address or a caller supplied callback. Its state occupies
14336 through 14759 inside the reserved 14336 through 15359 interval. It does
not overlap the common Value reply beginning at 16384.

The immutable input begins with this 128 byte envelope, followed immediately
by the complete four item kernel request, the actual 32 byte kernel output,
and the complete actual kernel arena. Integer fields are unsigned little
endian words.

| Offset | Meaning |
| --- | --- |
| 0 | `HIALPR01` |
| 8 | Operation zero |
| 16 | Actual kernel return code, within the original u32 range |
| 24 | Complete request byte count |
| 32 | Actual output byte count, exactly 32 |
| 40 | Complete arena byte count |
| 48 | Current outer issued sequence |
| 56 through 127 | Reserved zero bytes |

The original arena header is retained, including used bytes at 64, requested
growth at 72, ABI outcome at 80 and semantic outcome at 88. Growth is processed
before interpreting the used arena; a semantic result is processed before
success-only function inventory validation, as in the original bridge.

Entry requires a pending `HP_LIVE` request, the complete matching 128 byte
issued frame, the current sequence, matching flags and known cleanup state.
The leaf captures the complete input, issued frame and owner identity. Each
resumption compares their complete bytes and checks all captured extents and
allocation relationships. It measures an output, allocates its exact extent,
emits it, and then parses and compares the entire output again before setting
`HL_READY`. A replay of the completed sequence is refused. A caller buffer
resize preserves this custody and resumes the same phase.

## Result and ownership boundary

For a wire result, `HL_DISPOSITION` is zero. `HL_WIRE` and `HL_WIRE_N` identify
the exact binary integer transport. Results are:

* Legacy success: `[0, [[name, bound], ...], None, 0, 0, 0]`.
* Finite success: `[0, [], peak, contexts, steps, depth]`.
* Semantic result: `[1, semantic, function, block, extra]`.

For attested growth, `HL_DISPOSITION` is one, the wire is empty, and
`HL_ARENA_NEEDED` is the original aligned `max(needed, old_size * 2)` size.
`HL_READY` equals the current sequence only after the final checks succeed.

The enclosing owner imports the values through the actual Value component,
adds the original opaque object identifiers, and completes the outer request.
This leaf never fabricates object identifiers or writes `HMC_OBJECT_FINISHED`.
The full Value import and owner dispatch remain separate composition gates.

The reader preserves arbitrary nonnegative big integers using the original
32 bit limbs. It rejects negative signs, invalid capacities, oversized limbs
and noncanonical high zero limbs. Text is validated as UTF-8 with the original
surrogate-pass behavior, including valid isolated surrogate encodings. The
successful function inventory and its order must match the complete request.

## Actual component evidence

The component was rendered and compiled twice by the retained actual B3
compiler without changing its original limits of 128 functions, 1536 blocks,
8192 operations and 16 block parameters.

| Input or output | Bytes | SHA-256 |
| --- | ---: | --- |
| HIA source | 134133 | `ca1b41fb88cdba5e49a63a0ee38129bb263e93982bd1a4808b8a7e77103cc292` |
| Native image, identical in both builds | 179128 | `b8dc82de7514ad471c3f7c304ed543d1ca232c2f93268b1ad18bfaec80763eb5` |
| B3 compiler | 641344 | `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9` |
| Unchanged live kernel | 546359 | `1619e04c3773f30776c60c45559bf4e1c77fb9c6cae3e180067584e54234522c` |
| Complete original observation ledger | 764125 | `313388a0fb4862e5b67abc4651495d3e60d7de2baf8394011e0382a4b8a1d0a2` |

The generated component contains 48 functions, 683 blocks, 2093 operations
and at most 11 block parameters. The qualification actually replayed all 327
recorded kernel calls from 17 original method identifiers and 322 complete
request packets. It compared the original results and all retained complete
raw arena/output captures. The actual original reader and complete packet
files are pinned independently.

All **407 component controls passed**: those 327 real kernel replays and 80
envelope, state custody, terminal output, replay, extent and malformed arena
controls. The run made 1827 native parser entries and 705 actual caller buffer
resizes in 7.615455304 seconds. The native mechanical probe issued the real
private pending frames; this scope does not assert a complete new owner path
or actual native Value ownership. All 8467 captured source files retained
their complete bytes and modes, and Git head, index and compiler were stable.

The first control run completed all 327 replays but stopped in a test-driver
assertion which incorrectly required a normal pending value after a negative
control deliberately changed it. The corrected driver verifies that refusal
preserves the actual incoming pending/completed values. The HIA source and
both native products were unchanged. Both runs remain recorded.

The construction and control records live under the owned
`hia-live-arena-port-d88f` evidence directory. The successful detailed record
is `native-controls-v2/parser/report.json`, 1047767 bytes, SHA-256
`3bc8872eec669d2588f9f96024219739e785dbaefb166aa32b80d1835dcd526a`.
This evidence grants only the native arena representation component gate.
Whole heap, installed product and whole native release qualification are
explicitly false until their independent composition gates complete.
