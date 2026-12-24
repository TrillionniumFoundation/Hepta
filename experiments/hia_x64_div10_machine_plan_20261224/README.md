# Explicit verified machine plan for the HIA u64 decimal leaf

Separate finite x86-64 SysV scalar experiment at exact Hepta #1420, no
standard opcode, compiler optimizer, default route or installed service
change. The source is the same already independently proved shift/add
division algorithm from Runtime #604, and the generator AST body is
checked byte-for-structure identical. Ordinary HIA Direct builds the
same scalar source. A separately authored explicit register machine
plan emits an exact 21-byte leaf, using the unsigned full multiply high
half and shift by 3. No GNU assembler, LLVM or Rust/C++ compiler creates
the explicit HIA candidate bytes.

An independent supplied-byte decoder accepts only that closed instruction
and SysV register/return shape, decodes the actual immediate and shift,
and invokes Z3 over the full uint64 range. Actual decoded quotient and
product/result extent obligations UNSAT, two structurally legal wrong
constants/shift mutants SAT, five structural mutations refused.
This is a proof relative to the explicitly modeled x86 mul/shift
semantics and source quotient; not arbitrary machine state/refinement
or security-proof authority.

The independent comparisons compile an actual C++ x/10 leaf (GCC
14.2.0 -O3) and Rust x/10 leaf (rustc 1.95.0 -O3), and compare their
actual function symbol bytes. The C++ compiler's 21-byte machine body
is **exactly identical** to the own directly authored HIA plan; Rust
machine body is 24 bytes. Ordinary HIA stack-based source body 792
bytes plus 57-byte public wrapper is a distinct plan.

Both C benchmark modes validated 262,144 actual deterministic inputs
per arm against integer division, then 9 rotated trials per arm,
2,097,152 calls per trial, identical checksums. First mode compares
shared C++/Rust functions to a direct RX mapped explicit plan; second
isolates the three direct whole leaf bodies by mapping actual exact
C++/Rust function text with equivalent alignment/live executable
mapping, no relocations or external calls in those bodies. Preserve
both timings, not just the favorable mode. Isolated-text median
CPU/call (observed): HIA explicit ~3.432ns, GCC ~3.567ns, Rust
~3.430ns; ordinary HIA Direct ~22.406ns. First mode medians differ
with distinct mapping and call layout (see summary). Other jobs were
active, and tiny-call CPU time includes identical C indirect-call
loop costs; these timings cannot establish universal superiority.

This demonstrates that a context-selected direct plan can match actual
optimizing compiler machine text for one exact operation and cut the
current ordinary HIA overhead. General agent machine-plan syntax for
mul-high, full cross-platform codegen, scheduling and complete verifier
are separate remaining tasks. No automatic adoption or global performance
proof.
