# Native F32 patch primitive: independent frozen-source review

Reviewer: `repo_audit`. Read the generator, generated HIA, synthetic fixture
builder, frozen fixture, protocol and qualification driver. Checked five
local file pins and 324 compiler-source pins; parsed Python without executing
it. No checkpoint, model or native library was opened or run by this review.

**No static blocker was identified for one qualification under the frozen
protocol and its stable, separate-buffer contract.**

| Source | SHA-256 |
| --- | --- |
| PROTOCOL.json | 7bd2bf85ddb379ce0b33b7ea0107b9f6b82153f3871dbf700d27135389cfb430 |
| build_source.py | 21f163f3c51a95a62f5572b609c82c73b324accae8d0b858833d767e8bfadd10 |
| patch_f32.hia | 71b61f0b1e3b99183e7543f688ea76056ef1d58e0ffff5fc01cbb32b8bf61e7d |
| qualify.py | 45a0cc606494ea6ef56f4c4d53f3c86deb77cbb8862f92d33b7b3a43e8a7cc92 |
| SYNTHETIC_FIXTURE.json | 5d149e3773618b5d0a160cfa6bce615c8df512e0cb36f852634f7bdbf23daa5c |

## Two-phase mutation invariant

The header is read only after its 12-byte minimum extent check. Admitted
word counts are 1 through 4096 and record count is at most word count. Exact
frame length is `12+12*count`; exact payload length is `4*words`. Therefore
all subsequent offsets fit well within even a 32-bit index domain.

The first loop checks every existing payload word for a finite binary32
exponent, including words not selected for editing and empty-patch cases.
The next loop verifies each complete record before any store: indices are
in range and strictly increasing, the expected old 32-bit word equals the
current payload word exactly, and each new word is finite. Strict ordering
implies uniqueness; signed zero is correctly distinguished by old-bit equality.

Only after both loops finish does control reach `apply_loop`. The sole call
to the writing helper is in `apply_record`; all error returns are reached
before this phase. With the frozen contract's immutable patch buffer and
separate exclusively owned payload, the second record read cannot change
the validated indices or values. A successful write changes precisely the
named 32-bit words. The fixed four byte stores fit the already checked
payload, and all loop/offset arithmetic stays bounded.

The finite test masks exponent bits with `0x7f800000`. It rejects either sign
of infinity and all quiet/signaling NaNs, while admitting finite endpoints,
subnormals and both zero signs. The program performs raw integer/byte writes,
so there is no floating-point rounding or arithmetic conversion.

This is refusal-before-write safety under the stated buffer contract. It is
not an atomic production-file transaction or a promise against interruption,
hardware faults, aliasing, concurrent mutation or arbitrary raw ABI callers.

## Qualification coverage inspected

The synthetic fixture has 29 cases: 7 accepted and 22 refused. Refusal counts
are eight status-10 extent/header cases, eight status-11 nonfinite cases,
three status-12 index/order cases and three status-13 preimage cases. Late
failure and the final record of a 4096-record patch exercise the two-phase
boundary. Accepted cases include empty and identity patches, signed zero,
finite extrema/subnormals, the full record bound and the final payload word.

The real-adapter part reads only a fixed, digest-checked isolated 9,988-byte
copy, validates all six contiguous F32 tensor descriptors and derives the
two ACT_B indices from its pinned header. It stages those two nonzero words
to positive zero as a mechanism test, rejects a stale forward patch, applies
the exact inverse to the native-produced staged bytes, and rejects a stale
inverse. Remaining payload words and header must match the original. The
whole restored file must equal the original byte for byte.

The driver uses formal Core/encoding checks, fixed-workload evaluation and
isolated adoption before acquiring the official owned lease. It checks all
29 synthetic outputs and four shadow-adapter outputs, including complete
unchanged buffers for refusals. The original-key replay must not increase
the 33-row owned-call count. Close must leave zero active leases and retain
a SQLite backup. Three formal workload cases are additional work and are
not included in the 33 owned calls.

## Publication and scientific boundary

Public data is synthetic. Real payloads, old words, raw invocation arguments,
binding records and SQLite remain private. Source/manifest identity and tensor
authorization remain host responsibilities; the kernel does not infer them.
There is no model quality evaluation, forward/backward, trading action,
live-weight activation or improvement proposal in this qualification. Exact
inverse recovery demonstrates the byte mechanism, not policy improvement.

Approval is for the frozen one-run qualification, not a blanket retry after
an unknown native outcome. Retain failed logs/state and review the actual
saved terminal/output evidence before making a passed claim.
