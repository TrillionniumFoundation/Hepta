# Optional HIA immutable-key cache

This candidate addresses repeated normalization of small object keys in the
ordinary selected JSON wire owner. It is development work. The preceding
source-bound cloud r7 run remains HOLD: its original native-timeout assertion
measured 7.024678764999408 seconds against an unchanged 5-second limit. The
earlier executor session 96283 remains unknown. This candidate does not qualify
either run or replace a complete source-bound cold/full gate.

## Ownership and supported capability

`NativeJsonWire.encode_ordinary` may request the HIAWIR03 capability for the
fresh `ForeignGraphObserver` it creates. The bridge verifies the exact class,
original constructor and observation methods/code objects, original instance
field layout and exact registry dictionaries, and the builtin integer-limit
observation. It does not traverse or serialize the graph. Explicit formatters,
custom and virtual observers, instance method replacement, and replaced class
methods remain on the uncached HIAWIR02 path. `encode_observed` and ordinary
low-level `WireSession` construction retain HIAWIR02 unless the private builtin
capability is explicitly requested and all its facts match.

The capability assumes these interpreter transport definitions remain stable
through one synchronous session; it does not promise equivalence under
asynchronous monkeypatching of the interpreter or bridge. No callback is
introduced to opt into the cache. Opaque values and string subclasses still
receive their original HIA type rejection. Exact strings are immutable, and
the observer retains strong references with nonreused handles.

The low-level private capability argument is used by protocol tests with
truthful observers. It does not establish a no-hook guarantee for manually
corrupted internal registry dictionaries, monkeypatched `struct`/builtins,
or other arbitrary hosted-runtime mutation. Those extensions remain outside
this fresh ordinary-observer capability.

HIA owns cache lookup, capacity, slot collisions, UTF-8 copying, and admission.
It saves only the bytes of a key whose original mode-1 preflight has already
completed successfully, including the original per-string byte budget and
surrogate checks. Later mode-1/mode-2 normalization of that same handle and
codepoint length can reuse the saved bytes. Graph node/depth/queued budgets,
collision detection, sorting, aggregate output budgets and all non-POINTS
observations remain in their original stages. Values are not cached.

There are 1024 slots of 160 bytes. A slot stores the nonzero handle, codepoint
length, UTF-8 byte length, admitted JSON width and up to 128 UTF-8 bytes. Only
keys of at most 32 codepoints are eligible. `handle & 1023` chooses a slot. An
occupied slot belonging to another handle is a miss and remains unchanged.
Full capacity, collisions and long keys resume uncached HIA normalization;
none adds a refusal or reduces the accepted byte/node/depth domain.

## Versioned native protocol

HIAWIR02 keeps its 104-byte initial frame, original workspace size, continuation
replies and state writes. HIAWIR03 uses a 112-byte initial frame with the same
first thirteen words and capability word 1 at byte 104. It requires renderer
fact 0. Replies must retain the session's version. Truncated/extra frames,
unknown capability values, a mixed reply version, and an inconsistent workspace
length are protocol refusals before a foreign observation. The initial
workspace must be fresh and completely zeroed; resetting only its magic is
not a supported new-session operation. Initialization nevertheless clears
`CACHE_BASE` before selecting either version, so HIAWIR02 cannot accidentally
reuse a stale capability pointer.

The new protocol adds exactly 163840 workspace bytes before the existing
8192-byte HIA binary64 formatter workspace. Header word 648 points to the cache;
words 656, 664 and 672 count cache hits, misses and stores. The original protocol
leaves these formerly unused words zero. A private continuation workspace is
still trusted state; arbitrary forged scratch contents are not an accepted
input domain.

## Required evidence

The original compiler limits and 3/5-second caller assertions remain unchanged.
Acceptance requires the original three Core controls, original 19-case/228-step
legacy full-state comparison, independent cached/uncached byte and error
comparisons, capacity/collision controls, custom-observer request equality,
protocol/output/workspace canaries, and an actual original three-budget run.
Those are separate from complete ordinary-caller, installed-wheel and matching
source cold qualification. The retained encoder and unsupported foreign option
or renderer domains described by the ordinary entry profile remain explicit.


## Explicit integration of the independent fact profiles

The D5/main integration preserves the three already separate protocol domains.
The main branch's combined fact cache and admitted-key fallback receives new
versions instead of changing an existing wire definition or cache counter.

| Version | Scalar facts | Key fallback for facts | Paired encoding children |
| --- | --- | --- | --- |
| HIAWIR02 | Original observations | No | No |
| HIAWIR03 | Original observations | No | No |
| HIAWIR04 | Original 256 non-evicting slots | Original admitted-key summary fallback | No |
| HIAWIR05 | Original 256 non-evicting slots | Original admitted-key summary fallback | Yes |
| HIAWIR06 | 1024 evicting slots | No; an evicted full handle is observed again | No |
| HIAWIR07 | 1024 evicting slots | Only after an admitted key's complete retained handle matches | No |
| HIAWIR08 | 1024 evicting slots | Same as HIAWIR07 | Yes |

Versions 06/07/08 have a separate 40960-byte facts region in addition to the
163840-byte key region and original printer workspace. Their header slots
680, 688, 696, 704 and 712 contain the facts base and current kind, size, a and
b. Slots 720, 728 and 736 count hits, misses and occupied scalar slots; the
last counter does not count replacements. Versions 04/05 retain their former
header layout, workspace extent, 256-slot policy and counter meanings.

The new fallback never supplies a container or subtype fact. On a fact-slot
miss it compares the complete nonzero handle against the admitted immutable
key slot, restores only string kind and its original codepoint length, and
clears the two remaining summary words. A third colliding key cannot borrow
the first key's identity. Failed lookup resumes the original observation and
every original HIA admission step still runs. No value bytes, container cursor,
digit-limit observation or graph decision enters the cache.

The new versions use the original 112-byte capability frame, exact reply
sequence/opcode/length admission and stable builtin transport capability.
Version 08 requests the same adjacent key-then-value callback pair, only at
encoding phases 115 and 145. Preflight key admission and the subsequent value
observation retain their order. Custom observers, changed primitives, explicit
renderers and unsupported capability values retain the original fallback or
refusal. Neither foreign callback nor numeric/output/compiler budget changes.

`WireSession` selects this composition only with the explicit private
`_fact_key_fallback=True` option and an admitted facts/summary capability.
`NativeJsonWire.encode_fact_ordinary` is the explicit version-08 entry.
`encode_ordinary` still selects the original version 05 while the integration
undergoes complete source-bound cold, ordinary-caller and default-distribution
qualification. The new entry is not a claim that the Python transport or the
whole repository has been replaced.

The complete D5 cache suite remains in `test_hia_json_wire_cache.py`.
The complete main suite is retained in `test_hia_json_wire_fact_profiles.py`
with explicit 07/08 selection and its own evidence directory. Its original
inputs, assertions, collision counts, callback order and refusal controls are
preserved. In particular, the original 06 test requires a colliding first
handle to be observed again, while the new 07 test requires that first admitted
key to survive through key fallback and the middle of three colliding handles
to be observed again. Both domains must pass on the same actual native image.

Earlier main-branch development results remain historical: reconstructed C4
source was 360431 bytes with SHA-256
`f8c6f109def6a1202351880292230489aab141757802f29facf2149a1e4de497`;
its original 89-case run passed 88 and failed the unchanged five-second caller
assertion at 5.383011797006475 seconds. The missing-dependency run was
incomplete; expanded C5 exceeded the original 8192-operation limit, its bounded
form was slower, and C6 also failed that original five-second case. Those
results are not receipts for versions 07/08 or for this merged source tree.
