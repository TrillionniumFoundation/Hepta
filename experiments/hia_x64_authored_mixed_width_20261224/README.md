# Explicit native HIA-authored x64 mixed-width unsigned select packet

Exact #1616 parent `0af7a975d998181bc655f9894766007a959dafed`, tree
`66bc07ab69ce3603e3169a3a990239963f96ae95`. A separate local experiment following
#1634 finite three-u64 parity leaf. Does **not** modify any existing profile,
old checker, registry, owner/loan, install, security, default or production
route. No new physical host operation, no B3/CLI/HCL2 authority. Old specialized
supplied-object validation APIs actually refuse these new two source/objects
(6 actual refusal observations, retained).

The exact source `mixed.hepta` has `(x:u8,y:u32,z:u64)->u64`, no effects,
wrap-cast of low byte to u32, wrapping 32-bit sum, unsigned less-than,
zero-extension of narrow operands, select and 64-bit wrapping add. Separate
actual complementary `compare.ge` source derives with otherwise *exact*
source graph unchanged. The only admitted source choices in packet
preparation are these two exact shapes. Core source SHA and complete canonical
Core identities are independently preserved. Host supplies ordinary checked
Core and explicit agent-selected typed machine records, no target machine
bytes. Pure actual HIA Direct-machine `mixed_encoder.hepta` is a different
explicit version tag2 record encoder; fields `(tag,op,dst,src,imm)` are five
u64 values, canonical unused `imm=0`, low caller reg set RAX/RCX/RDX/RSI/RDI.
New ordinals 7 MOV32,8 ADD32,9 CMP32,10 CMOVB32,11 MOVZX8→32,12 CMOVAE32,
with 4 ADD64 and6 RET in the new separate tag2 format. HIA computes real
ModR/M and prefix/length; HIA chooses the exact no-prefix low byte vs REX=0x40
SIL/DIL form. The actual native u64-encoded instruction results contain
little endian machine bytes in low seven bytes and length in high octet.
Malformed records return zero (no target bytes). Host concatenates actual
native return bytes and existing ELF metadata only. Independent reference
instruction bytes are used for differential check, never output substitution.
Two actual 626-control native runs each 450 refusals, plus14 native selected
packet records; 3 source-shape refusals. Actual independently repeated 17-byte
mask-free direct text (unaltered source, no wrapper or second call):

```
lt: 400fb6c789f101c139f00f42c14801d0c3
ge: 400fb6c789f101c139f00f43c14801d0c3
```

MOVZX EAX,DIL; MOV ECX,ESI; ADD ECX,EAX; CMP EAX,ESI; CMOVB/AE EAX,ECX;
ADD RAX,RDX; RET. Both argument high portions are arbitrary outside declared
u8/u32 width. 32-bit operand results zero-extend; CMP uses unsigned carry;
CMOV stores exact 32-bit selected value, zero-extended. Correct low-byte REX
form avoids accidental legacy high-byte register selection. Actual existing
ordinary Direct stock objects from same two canonical Core also built.

Independent supplied-object verifier reuses original exact ELF binder but
separately decodes every actual instruction byte and independently evaluates
admitted Core graph at declared widths; consumes neither producer nor plan.
Each of two objects has 4 UNSAT full-width semantic and callee/RSP invariants,
3 SAT domain checks (all raw 64-bit registers arbitrary, including high
input bits), assumes a valid aligned mapped private caller return word,
no pre-RET data memory, stack modification or external call. Four valid
semantic mutations produce concrete SAT counterexamples: opposite CMOV,
reversed CMP, wrong ADD source, and true 32-bit instead of 64-bit final ADD.
Three malformed mutations refuse (wrong MOVZX REX, callee-save ModR/M,
premature RET). None executed. Initial wrong-add-operand negative was
misnamed wrong-width in the first isolated prepublication proof run;
corrected label and added actual width-change mutant before final proof.
No trusted general x86 instruction/ABI or whole-language soundness claim.

Actual native ELF-only link after proof: sole complete exported `mixed`
text, no imports or relocations, no second executable section, RX load,
nonexecuting stack, no RWX, actual loaded bytes independently verified before
and after. Two local final actual process runs per exact condition/corpus,
81,920 combined true full-RAX and six callee-save + RSP canary observations,
29,736,960 timed calls. Every raw input has nonzero high bits outside x8/y32,
explicit 32-bit wrap and both predicate outcomes. All exact same fixture rows
are passed to four arms: current stock Direct HIA, C++14.2, Rust1.95, new
actual HIA-authored direct text. Reference C++/Rust accept raw full u64 ABI
and explicitly cast same lower-width values; avoids typed function-pointer
mismatches in timing observer. 11 rotated/reversed paired rounds per
condition/corpus/run. Correctness compares independent integer fixture;
initial actual ge 20,480 full ABI checks succeeded but outer report refused
because driver checksum was decimal string versus host int. Only fixed
string/int exact receipt comparison, reran both full conditions twice;
initial raw driver output included separately and not counted as final PASS.

Paired speedups vs stock Direct 2.175–4.417×; vs same C++ 0.962–1.384×;
vs same Rust 0.961–1.250×. Variation in CPU timings retained, including C++
and Rust negative rows; near same-algorithm parity, no universal superiority.
Actual source and proof output repeated byte-identical, 126 independent
persisted identity checks; both final report/SMT evidence and first incomplete
harness observation included. No private host paths included. Local binaries
and raw synthetic corpora remain reproducible by source and pinned receipts.

Reproduce in exact parent checkout with existing CPython and pinned Z3 4.15.4,
C++14.2/Rust1.95 GNU ld. Set `PYTHONPATH` to exact parent and solver; run
`generate.py output-final`, `verify.py output-final`, `old_refusals.py
output-final`, `benchmark.py output-final benchmark-final <rustc>`, repeat
into `output-repeat` and `benchmark-repeat`. `readback.py` independently
rehashes both and the separately retained initial harness negative. All
destination paths new. No deployment or cross-machine evidence. DENY_ALL.
