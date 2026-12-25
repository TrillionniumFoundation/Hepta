# Explicit sparse call-graph scan: proof obligations (unexecuted)
Source pins and guard in candidate.py. No original source changes, no new
state/layout or admission authority. The original source_program rewrites the
private count read to **byte(w,64)**, not a full word; preserve that exact read
before the new length guard. Count >128 or workspace length <875776 follows the
literal original scalar scan. New wrapper only exposes the original checker.

On the selected fast arm, n<=128 and w length>=875776. Every f<n gives
858368+128f .. +127 inside [858368,874752). Every 8-byte word begins at
858368+128f+8j (0<=j<16), so entirely inside the graph. Each readiness
word begins 874752+8*target for 0<=target<n and ends before 875776.
No overflow; graph and readiness intervals disjoint. Calls to fail use
original header state helpers, entirely inside this workspace domain. A
read-only complete word may load later bytes than a first invalid target,
but no trap or mutation is possible from those loads. Original read order
of relevant readiness slots and first invalid target is preserved.

For arbitrary bytes b[0..7], the existing little-endian get returns
sum(b[k]*2^(8k)). The after-k shift state equals floor(word/2^(8k)).
Its low byte equals b[k]. When packed=0 all remaining bytes are zero;
otherwise each byte is considered in ascending index (including zeros).
Precisely the same ordered nonzero target sequence as original. Each target
still passes original >=n fail55 before readiness read; on first invalid
return original fail with unchanged header/workspace prefix. For any
preexisting readiness word, arbitrary high/low bits, preserve its exact
zero test. Row update order, repeated rounds, pending count, final fail56,
and first error retention in fail unchanged. No graph write, no cache.
By induction on each row's nonzero target sequence, then rows/rounds,
both routes have identical ready flags, original state writes, return or
failure, and entire final workspace. For fallback all original possible
short-buffer traps, prefix effects, malformed count preserved literally.
The source-level observable read order of irrelevant zero bytes differs
only on the proven complete private graph arm.

Actual tests to execute after CPU release: original B3 custody and exact
classic/keyword original source generation; only one exact changed Core
function, no limits exceeded; helper standalone fresh source mapping via
actual admitted B3 compiler, independent VM and native paired outputs/full
workspace/canaries, preserving post-trap workspace where shared fixture
observes it. Cases n=0,1,7,8,9,127,128,129,255; workspace lengths 0,64,65,
858367/8/9, each selected row word boundary, 874751/2, 875775/6/7, 1MiB; dirty
headers/marks/graph with invalid target at all128 positions and across word
boundaries; zero/nonzero/high-bit bytes, >1 marks, DAG, cycles, self edges,
earlier invalid later valid, multiple invalid same word, prior error/cursor,
short/trap after prior successful row writes. Unsupported malformed n>128
must preserve original fallback, not force larger unsafe allocation. Compare
only bounded actual native tests under unchanged owner; preserve any real
resource refusal. Independent reference model validates actual full outputs
and complete workspace. Actual full old/new classic and keyword compiled
programs same input, output/status/workspace byte equality, including
original name/CALL, explicit trap/refusal and large self-source. Timing
thresholds to be set after actual correctness; static row counts are not
wall-clock measurements.
