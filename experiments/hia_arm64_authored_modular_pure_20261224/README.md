# Bounded authored AArch64 modular pure CALL26 objects

Separate explicit experiment on exact #1617 c04555df2c2092cd6be39923eaa990eaa2e64454,
tree39d6c1a54b450ddb577d95a5f4ff81bdd3f496ba. Existing typed workspace/native
module interface and HIALNK01 remain x86_64-only; existing HIAA64O1 retains
its no-import/no-relocation contract. No default or installed route changed.
This separate hosted typed contract accepts exactly two distinct modules,
one exported pure u64 function per module, exactly one external call from
caller to callee and no reverse import. Parameter/result/effect declarations
must exactly match, 0–4 u64 arguments, one u64 return, one block per module,
<=4 operations per block, ordinary unsigned wrapping const/add/sub/mul and
one call only. Hosted exact graph/name/signature check projects the unchanged
function bodies to ordinary verified closed v8 Core; no stock target retarget.
Existing actual HCFG6402 native canonical JSON source packet author consumes
that Core directly. No host target-byte construction or source body rewrite.

New HIA machine owner reads the real packet and authors two explicitly framed
independent 288-byte module bodies to separate output ranges, with an actual
computed caller CALL26 offset and zero immediate BL placeholder. Native lowerer
verifies exact two-function/rank, one inbound external call, pure arithmetic,
return/slot bounds before writing anything. Output header records each body
length, relocation slot and 80-byte frame. Host transports exactly those
native-authored ranges to separate native containers: unchanged callee
single-export closed ELF geometry and new HIAA64R1 native caller ELF writer.
Caller input has exact magic, name lengths, text length288, one aligned
relocation offset, reserved zeros, ASCII identifiers, raw actual text;
one BL placeholder only. New native writer computes every section/symbol/
string/relocation/header/padding byte; R_AARCH64_CALL26 (283), undefined
STT_FUNC symbol, zero addend, no other undefined symbol or relocation. All
original resource/outer caps preserved. Neither stock writer nor x64 linker
is altered. Independent hosted object checker checks entire exact section and
symbol layout and the actual target call; complete target body proof retained.

Actual new lowerer source19 functions/223 blocks/805ops, direct stock A64
helper139496B, glibc DSO199160B,27 spans/149 internal/19 abort calls.
Actual new caller writer8 functions/83 blocks/426ops, object58400B and
DSO67408B,9 spans/63 internal/8 abort calls. Both independently repeated
byte-identical helper objects and DSOs with exact source/core/linked pins.
Each actual helper uses sole f0 export, GLIBC_2.17 abort and exact RX/RELRO/
NOW/NX link audit. Two genuine typed graph sources, each 864B actual native
packet, two 288B independent machine images, four actual ET_REL objects
(caller1048B and callee984B per graph). Caller relocation offsets72 and48;
no substituted reference packet or target body. 24 actual helper calls:
8 successes, 3 native source malformed controls and13 raw lowerer/container
no-write refusals. Host separately tests ten typed contract refusals;
parser scratch may change on malformed JSON and no downstream generation.

Real GNU AArch64 static linker resolves both actual caller relocations;
linker remains hosted, native linker not claimed. No final dynamic/TLS/
constructors/unexpected relocation sections, exact static loader/segment
controls. Each linked caller differs from original object at its single
CALL26 word only; signed target displacement216/240 resolves exact callee
start, all other572 bytes per graph equal. Independent actual linked-body
full machine decoder proves4 all-input UNSAT results with distinct saved
LR/SP and frame/caller-clobber discipline;2 wrong arithmetic SAT and2
wrong target controls refused, no mutant execution. Genuine Linux A64 QEMU
ELF22216B SHA4519ecd5340cc8bbe9701c4f21d3fa9f2fd6e47070f2b02614daba0e6b3b873c.
196/196 independent expected results from four exported callable ranges;
actual x0/x18/x19–29/SP, eight entire private RX mappings and complete
loaded body equality before/after,24 mapping-parser controls. Original
host/guest CPU10/AS256MiB/STACK8MiB/FSIZE16MiB/NOFILE32/CORE0 and alarm20/
wall20 preserved. First actual run reached complete target validation but
post-observation receipt assembly referenced stale object digest key; retained
raw outcome, corrected only receipt lookup and reran exact same ELF;
fresh actual exit0/Stderr0 with independently persisted readback over all
24 helper calls, four objects, two external CALL26,1144 nonreloc bytes,
4 UNSAT and196 actual target observations. No physical ARM64, Mac/Android,
whole compiler self-hosted, native final linker, generic modules, production
or authority claims. DENY_ALL.
