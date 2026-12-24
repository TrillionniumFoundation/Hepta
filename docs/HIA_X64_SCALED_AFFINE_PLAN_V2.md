# Explicit x64 scaled affine plan v2

This independent selected scalar-module profile adds exact register-only 64-bit
scaled LEA (SIB scale 1,2,4,8) and signed immediate IMUL8/IMUL32. It does not
change the older scalar-leaf module plan, ordinary Direct or any Agent/Runtime
default. The agent submits a complete explicit plan bound to canonical v8 Core
source SHA256; no implicit profitability search or register selection occurs.

The encoder and independent supplied-byte decoder are distinct source modules.
The decoder permits one REX.W and only the defined register forms, requires
one terminal RET and no tails/branches/stack/data-memory operations, and
refuses nonvolatile registers, RIP/missing base/index, unsupported prefixes and
unknown opcodes. It constructs the exact full-u64 bitvector result across
every input under the original caller stack model and proves integer callee
state unchanged before RET. Proof unknown/refuted/unsupported never authorizes
publication. The complete object and selected solver/checker identities are
bound and rechecked before and after atomic create-only publication.

Observed predecessor research #1470 on the six affine leaves: actual
149,220 full SysV ABI/value observations, valid byte scale mutant SAT and
incorrect plans refused; 13 paired complete workload rounds with v2 2.061
ns/call, GCC 2.184, Rust 2.169, original ordinary HIA 6.247. This is one
finite measured host workload, not a universal speed ranking or adoption.
The current source gate includes independent actual linked-loader/ABI controls
on the same six leaves and precise new plan/version/byte refusals.

The canonical source and plan fixture produce object SHA256
df358de04dd28e5de724f9474cfa66faebfe3664a24dade51a7be1f4e88d6a4a.
No whole-program or whole-ISA safety proof, public arbitrary execution,
ordinary Runtime installation, or source activation is asserted.
