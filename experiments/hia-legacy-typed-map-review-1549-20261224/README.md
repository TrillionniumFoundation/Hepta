# Explicit legacy typed-map review, original narrow #1406 scope only

Separate additive source-map review projection. This does not extend,
modify, or substitute the original typed parser, verifier, VM, physical
adapter, receipt validation or any original refusal. Ordinary Core,
default backend, normal typed f64, standard f64 XMM ABI, installed MCP,
production selection and owner authority unchanged.

Original #1406 exact commit5feb9013cd155f52ac0970856fc44760bbbd4eb3,
tree c78f79dc58fcb0c4e0516afb49b046f4360caa1f. Seven original
source preimages (typed parser/qualifier, original finite-add
emitter/verifier/qualifier/observer and closed scalar ELF layout binder)
are actually compared byte-for-byte against exact clean stock #1549
50fa70272c8f5528172b644b21d3d5630890e451 tree
7525e5bbc2edd81efe5c127950244954aa06df04. All identical.

## Exact contract

Dedicated experimental schema hepta.hia.experimental.fp-scalar-program.v1
and exact explicit profile
hepta.hia.experimental.fp-scalar.finite-rne-add-status.v1.
Single operation f64.add.rne.finite.status only; two logical f64
arguments and a pair (u64 status, f64 result). Nonfinite inputs refuse
with status1/result0, finite valid inputs status0. RNE, gradual
subnormal, signed zero, finite overflow infinity, exact incoming
FP environment restore; no exposed status flags. Original physical
adapter hepta.hia.experimental.x86_64.binary64-add-finite-rne.v1:
u64 raw bits RDI/RSI -> RAX status/RDX result bits, not standard
typed XMM ABI. This intentionally differs from newer #1638 canonical
NaN all-encoding raw single-result hardware packet and #1642
raw triple mixed single-result packet. No substitution, no reinterpretation
of source/receipt by identical physical bytes.

The explicit new review request profile is source-only and pins the
original source SHA, exact original profile, existing physical adapter,
target scope and original contract. Only source-only or exact legacy
x86-64 diagnostic labels are admitted. No A64 extension. The wrapper
calls unchanged original assemble_typed/verify_typed, checks exact
Core identity and map tokens, then independently checks every source
byte half-open interval, one-based line/column, lexeme equality,
nonoverlap and six definition-use edges. Original source map object
is preserved verbatim (including standard_source_map=False). The new
result is a separate review projection; it does not compile, execute,
bind, register or authorize any artifact. Fresh exact projection
comparison refuses stale/mutated map/contract/core/authority.

## Actual unchanged original qualifier replay

The exact original qualify_typed.py was executed unmodified on current
exact stock source and existing Z3 4.15.4 dependency. Actual result:
**82,180 native calls**, 4,109 inputs ×10 actual MXCSR modes ×2
independently sealed original typed artifacts, all actual results
match original rational VM and independent integer oracle, exact
incoming MXCSR restored. All **22 original refusal controls** match
historical control names *and exact diagnostic strings*: ordinary
assembly/Core refusal, missing explicit profile, illegal type/op/SSA/
return/effects/CR, modified typed Core/attrs, invalid bit args,
missing physical adapter, stale source/receipt, changed proof and
fabricated proof scope. No original check altered.

Actual fresh raw observation6,806,892 bytes SHA256
82366462a2eeeda7cf4a979fd4921e696b5ac033b12f3a26291a94ebbb119223
exactly equals the historical #1406 raw observation pin. Both exact
logical source/Core/map identities match historical results (21 spans
each), distinct logical identities with identical physical object and
linked image. Original object784 bytes SHA256
2fb7bde712cb64d2ed6620a98b53047bf0bbb05ba8d7bad5f87e8c040d7c5c13;
linked13176 bytes SHA256
9b7ee273dd6b5dd2148bdeb6095cac1acae6fadb37c18736a19c3fe17c095c4a.
Actual replay report11,242 SHA256
fa61d8d331024c075bad09895ca18494848d42d5cd32aa9825c52e689bac3ab1.
Raw individual observations and executable binaries remain private;
replay report and exact compact original fresh source/Core/map/
adapter receipt/proof-query archive are preserved, as original
scope. No new typed execution beyond unchanged original test.

## Actual new read-only map review

5 positive reviews: original LF, original CRLF, same semantic source
with CRLF, no final delimiter, bounded 32-char names. Every independently
checked original source map has21 spans and6 correct bindings; exact
original LF/CRLF map and canonical Core bytes match actual new
original replay artifacts. Three equivalent source spellings LF,
CRLF and EOF no final delimiter preserve semantic Core identity
but have distinct original map/source identity. Separate originally
different logical exports stay distinct.

26 actual request/original typed negative controls (new raw adapter,
mixed or multiplication op, finite status contract changes, typed
shape/source identity, wrong target, missing/extra execution scope,
invalid source syntax). Seven actual changed projection refusals,
including a same-semantic-Core stale LF map against CRLF source.
Three actual read-only CLI results: original LF, CRLF, and correct
refusal of newer raw packet adapter. Actual review report153,220
SHA256 1ec6e856597ea9ccabe8e5c737546c558431382255d84a5d8e37d5f6875f05ea.
No machine compilation/execution performed by this new wrapper,
and no new public catalog/installed MCP or ordinary typed FP change.

## Reproduction

Use exact clean stock #1549 checkout and immutable original #1406 Git
objects, existing Z3 4.15.4, native x64 Linux and normal linker/toolchain.
Run original unchanged qualifier separately with fresh output (existing
solver package on Python import path). Then actual review:

    PYTHONPATH=Z3 python3 -B CORE/experiments/hia_typed_binary64_20261224/qualify_typed.py NEW_REPLAY
    python3 -I -B EXP/verify_map_review.py --hepta CORE --z3-package Z3 --replay NEW_REPLAY --output NEW_REVIEW
    python3 -I -B EXP/legacy_typed_map.py --hepta CORE --z3-package Z3 --source EXP/LEGACY_LF.hepta.experimental --request EXP/LEGACY_LF.request.json

Other included request/source examples preserve CRLF and deliberate
newer raw-packet refusal. Review output is explicitly nonexecuting.
General typed arithmetic, a standard native floating ABI, cross-platform
typed physical adapter, complete backend/formal proof and any installed
registry/discovery changes remain separate work.
