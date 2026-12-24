# Versioned v2 explicit constant-divide machine-plan variants

The original v1 proof/decoder remains unchanged and rejects v2 objects.
The v2 explicit selected API accepts the same exact primitive v8 constant
division source contract as v1, with a different plan schema and full
supplied-byte validator. No ordinary Agent/Runtime selector is changed.

The agent must explicitly choose either:
- power_shift: actual 8-byte MOV RAX,RDI; SHR immediate; terminal RET;
  no magic field and no search.
- mulhi_add_shift: actual 28-byte MOVABS RAX; unsigned MUL RDI; SUB
  RDI,RDX; SHR RDI,1; LEA RAX,[RDX+RDI]; SHR immediate; terminal RET.
  The magic and shift are explicitly supplied, not inferred by compiler.

The separate validator decodes the complete actual object/leaf and proves
under original scalar Core for every uint64 input: original domain
satisfiable, no unsigned wrapping in the actual intermediate product,
subtraction, halving and addition, and exact quotient in full RAX.
A bad plan, unknown proof, structural mutation or mismatched Core refuses
create-only publication. The v1 decoder cannot silently accept v2 and vice
versa. Caller valid stack/return remains a modeled precondition, no
arbitrary whole ABI or ISA proof.

Ten distinct divisors are actually qualified on the isolated source:
power of two 2,4,32,2^63 and add-back 7,14,19,31,63,65535. For each
divisor actual independent object proof and real linked-loaded text
identity plus 4,112 uint64 ABI calls match independent integer division
(41,120 calls). Three structurally valid but wrong plans have actual SAT
counterexamples; malformed object and plan, and v1/v2 cross-admission
are rejected. Tests do not establish that every possible divisor has
an admitted plan, or that each selected plan is globally fastest.
A candidate is accepted only after independent proof.

This profile is separate from ordinary HIA Direct build, existing scalar
leaf module and hosted MCP. Runtime/installed/native target selection and
other architectures remain explicit separate gates.
