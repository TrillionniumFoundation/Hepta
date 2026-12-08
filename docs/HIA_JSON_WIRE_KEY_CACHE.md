# Optional HIA immutable-key cache

This candidate addresses repeated normalization of small object keys in the
ordinary selected JSON wire owner. It is development work. The preceding
source-bound cloud r7 run remains HOLD: its original native-timeout assertion
measured 7.024678764999408 seconds against an unchanged 5-second limit. The
earlier executor session 96283 remains unknown. This candidate does not qualify
either run or replace a complete source-bound cold/full gate.

## Ownership and supported capability

`NativeJsonWire.encode_ordinary` may request the HIAWIR05 capability for the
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

## Versioned immutable observations

The native continuation keeps the existing protocols distinct. A private
option is a capability request; the exact builtin observer and transport
identity checks must still admit it before the selected protocol is used.

| Protocol | Selected capability | Scalar layout | Adjacent child replies |
| --- | --- | --- | --- |
| HIAWIR02 | Original uncached transport | None | Separate |
| HIAWIR03 | Immutable key bytes | None | Separate |
| HIAWIR04 | Immutable summaries | 256 first-admitted slots at byte 16480 | Separate |
| HIAWIR05 | Immutable summaries and paired children | The unchanged HIAWIR04 layout | Paired in encoding phases 115 and 145 |
| HIAWIR06 | Explicit replacement facts | 1024 replacing slots in a separate 40960-byte region | Separate |

The ordinary entry requests HIAWIR05. Its key cache, summary cache and paired
transport flags must all be true after admission. Its replacement-fact flag
is false. The `_immutable_summaries` and `_builtin_facts` private options are
not aliases: the former selects the existing HIAWIR04/05 layout, while the
latter selects HIAWIR06 and does not combine paired children with that layout.
The main branch's independently authored replacement-cache behavior is kept
under HIAWIR06 so that existing HIAWIR04/05 frames retain their meaning.

HIA owns all summary lookup, collision handling and admission. Only an actual
validated SUMMARY for an exact builtin None, bool, int, float or str may
populate either scalar cache. Lists, tuples and dictionaries are observed
again, so their live contents and traversal cursors remain current. Node,
depth, queued-child, string, number, collision and output-budget checks still
run at their original stages. LIMBS, POINTS, DIGIT_LIMIT and renderer
observations retain their original order. No input, output or compiler bound
changes.

For HIAWIR04/05, `handle & 255` selects one of 256 slots of 40 bytes. An empty
slot admits its first nonzero full handle and the four received SUMMARY
words; a different handle never replaces it. Header words 680 and 688 retain
the summary source and string size. Words 712, 720 and 728 count saved
observations, occupied scalar slots and scalar hits. An independently
admitted key entry may supply the same immutable string facts only after a
complete-handle match.

For HIAWIR06, `handle & 1023` selects one of 1024 slots of 40 bytes. A complete
validated immutable SUMMARY replaces a different handle in the selected
slot. Header word 680 records the facts-region base; words 688, 696, 704 and
712 hold the current kind, size, a and b. Words 720, 728 and 736 count restored
facts, misses and occupied slots. The stores counter counts occupied slots,
not cumulative replacements. On a facts-slot miss, an independently admitted
key entry can supply the immutable string kind and original codepoint length
only when its complete handle matches. An unrelated colliding key cannot
supply those facts. This preserves the main branch's three-key collision
control, including a middle key that must be observed again after both
available entries belong to other full handles. Numeric collisions retain
last-writer replacement without a key fallback.

All cached protocols use the admitted 112-byte initial frame and capability
word 1. Every reply retains its selected version. Opcode, sequence and complete
reply length are checked before cached facts are written. A cache hit changes
the next HIA phase without leaving a pending foreign request. HIAWIR04/05 do
not acquire HIAWIR06's extra workspace region or reinterpret its header.

The immutable-summary and replacement-fact capabilities verify the unchanged
builtin primitives, kind constants and struct functions used by exact
SUMMARY observations. Replacing these definitions disables summaries, facts
and paired-child transport as appropriate; the admitted key-only profile can
still remain valid. Definitions must stay stable throughout a synchronous
session. This is not a security sandbox or concurrent mutation guarantee.

## Adjacent child observations in HIAWIR05

HIAWIR05 adds request opcode 7 to the unchanged HIAWIR04 summary layout. During
encoding phases 115 and 145, HIA supplies one dictionary's handle and entry
index. The transport calls the original child(handle,index,0) and then
child(handle,index,1), in that order, and returns their two nonzero handles in
the first two words of the ordinary 56-byte reply. No traversal, sorting,
normalization, admission or encoding decision moves into the transport.

The preflight key read, key admission and value read remain separate and keep
their original order. A dictionary SUMMARY still starts a fresh traversal.
Expanding an opcode-7 request into its two child observations must reproduce
the complete foreign-observation order, arguments, output bytes and error
outcomes of HIAWIR04. Foreign values are not observed before key preflight.
Custom observers, replaced methods, explicit renderers and older low-level
profiles retain their previous requests.

A pending observation is consumed exactly once, including when either
mechanical child call raises. If the key call raises, the value call does not
run. A malformed or repeated native acknowledgement is refused before its
contents are published. Request, sequence and version admission remain HIA
owned. The initial frame, workspace extent and original budgets are retained.

The continuation reads the private protocol word once per entry after the
original workspace-length guard and reuses it only through the initial
receive/admission branch. No writer can change that word in the reused range.
This does not cache a foreign observation or move the caller's budget origin.

## Merge controls and qualification scope

The merged controls preserve both layouts: HIAWIR04/05's 256-slot first
admission and paired observation controls, and HIAWIR06's 1024-slot
replacement, full-handle key fallback, live-container and digit-limit
controls. They also preserve malformed/replayed replies, replaced primitive
refusal, callback order, output/workspace guards and concurrent-session
isolation. The original five-second ordinary-caller assertion is unchanged.

Source generation and development-image tests are not a completed cold or
ordinary-caller qualification. Changed native source needs fresh source-bound
cold, distribution and consumer receipts. Previous failures and receipts
retain their original source and scope.

## Retained historical recovery and qualification record

The 2026-11-14 executor reset removed local candidate snapshots and raw test
artifacts. The original C4 HIA was regenerated from the exact
65179cc083c5b3d9e8530e98410aef4f943cf069 source baseline and the retained
authoring edits. The generated 360431 bytes exactly match the previously
observed source SHA-256
f8c6f109def6a1202351880292230489aab141757802f29facf2149a1e4de497.

The reconstructed bridge, new control tests and this document have new byte
identities. They require new test receipts. Regenerating identical HIA source
does not recover a lost raw receipt or establish a new qualification.

Historical failures remain failures: the original baseline locally exceeded
the unchanged 5-second caller assertion; C4's complete original 89-case gate
with the pinned Z3 dependency passed 88 cases and failed that assertion at
5.383011797006475 seconds. A previous C4 run with one missing-dependency skip
was incomplete. The expanded C5 exceeded the unchanged 8192-operation limit;
its bounded form was slower in the measured same-host comparison. C6's narrow
admission-word reuse also failed the unchanged 5-second case. No full cold
qualification, ordinary-caller qualification, runtime compiler-pin upgrade or
production activation is established by this development work.
