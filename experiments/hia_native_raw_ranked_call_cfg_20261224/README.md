# Explicit raw canonical HIA ranked internal-call source, packet and A64 words

This extends the raw-source CFG experiments to two pure u64 functions, a sole
exported entry calling one distinct internal function, both with variable
ordinary ASCII identifiers. Original typed Core admission remains mandatory.
Each has one explicit two-u64-param block and an ordinary u64 return;
the caller invokes the internal function with either local argument in either
order, then uses wrapping add/sub/mul over its three available u64 slots; the
callee uses one wrapping arithmetic op over its two parameters. Return may
select any preceding u64 slot. The raw grammar is exact v1/v2 explicit
syntax including canonical JSON function attribute; v2 star/expanded syntax,
escaped attributes, generalized CFG, recursion, more functions, effects and
arbitrary whitespace are outside this experiment. Raw and identifier caps are
unchanged (8192 and 128). Per-function SSA scope is distinct, allowing identical
local names in different functions. The native name fold checks the sole
export, roster uniqueness, callee identity, exact formal/block identity and
all local references. Native rank is exactly [1,0] for this fixed topology;
self-calls or unknown callee cannot produce a packet.

The HIA-native DFA yields actual raw name and variable arithmetic opcode events;
native bound descriptor/packet words form the full 108-word HCFG6402 packet.
Host relays actual native byte/slot outputs; ordinary reference packet bytes
are independent comparisons only and do not produce actual target words.
Original exact native lowerer emits 576 A64 bytes per approved packet under
the original output and workspace contract. Both stock x64-host builds were
checked for exact object→linked text, closed abort import, exact call relocation
patches and complete live text before/after. This is a stock host experiment, not
B3 or actual physical machine execution of the resulting A64 text.

10 native source descriptors and 210 exact original map spans, including raw
JSON callee reference content, actual ordinary Core verified with 570 ordinary
VM cases; 17 actual native lowerer calls (10 accepted, 7 no-write refusals).
Native grammar, semantic and malformed scalar controls retained. All actual
native source execution used the original 20+3 owned subprocess policy.
The first actual source attempt stopped at a deterministic native descriptor
error: a redundant mask incorrectly rejected bit 5 (valid opcode 4). Its
exact pre-correction source, owner and failure identity are preserved; a small
source correction removed only that redundant rejection, retaining exact
native block descriptor reconstruction. The corrected fresh actual run passed.
No timeout, resource retry or changed owner limit.

Independent nonexecuting machine proof validates the exact supplied words,
80-byte frame, saved/restored LR, argument stores, exact forward BL target/rank,
callee argument order, both function returns, caller volatile registers,
bounded private slots and exact terminal padding. Pinned Z3 4.13.3.0 under
5000ms timeout proved 40 bit-vector obligations UNSAT. Wrong BL target mutation
was refused and wrong callee arithmetic produced SAT, never executed.
All ten full actual native texts match independent original mnemonic assembly
with no relocations. Original ordinary source remains separate.

Exact historical original source commit 5eeb378bf008d70921eef9cae3702146a9a755a6
tree ac8903994ea8e0fb5646b56dea26416c9cecf88b.
Corrected frontend source SHA256
882bd40c5d1c21f853194a1ccbeb6b14ab42ed00f9bab9288a1688188899d16f.
Original unchanged HCFG6402 lowerer source SHA256
423eb84dee2cfeb2e1c8bf1cdf8cfef736de9d1b3195c9bbc3df95db427a6ee4.
Actual corrected source report SHA256
fb91efebef03ea27c1fff3e91e4f47a6a9282f5a6398235faa183195a4d5ec5d.

No QEMU or guest target attempt, no retry or workaround for the earlier
separate raw-loop target preflight disk-capacity refusal. Static proof and host
word generation are not A64 execution. No default/profile/admission changes,
no installed, general termination, whole-language or production claims. Caller
relayed state is unauthenticated and no authority transfers to it.

Reproduce with exact historical source and exact prior frontend:

    python3.12 -I -S -B author.py --source-root <exact-1702> --prior <exact-1778-front.hepta> --check
    python3.12 -I -S -B qualify.py --source-root <exact-1702> --output <fresh-source-run>
    python3.12 -I -S -B static_proof.py --source-root <exact-1702> --receipt <source-run/report.json> --receipt-sha256 <exact-sha> --tool-root <pinned-tool-root> --output <fresh-static>
