# Terminal cross-product proof decomposition

Let A be the original caller/loader/stack assumptions. Let the independently
interpreted Core outcomes be (r_i, a_i, v_i, m_i), and the machine outcomes be
(s_j, b_j, w_j, n_j). Guards r_i,s_j are formulas over the complete original
symbolic inputs, including arbitrary raw BV64 argument words, initial stack
state and caller-byte array. Abort flags a_i,b_j are outcome-kind constants.

The original first four obligations are retained without change: A is SAT;
machine memory-fault guards and ABI-fault guards are UNSAT under A; every input
under A reaches at least one terminal outcome in each model.

The optional strategy constructs every P_ij = r_i AND s_j. It independently
proves A implies OR(P_ij), and separately proves no two Core guards and no two
machine guards overlap under A. Thus every input satisfying A selects exactly
one actual outcome in each model and exactly one cell. Both sides, not only
the Core path partition, participate. All abort outcomes remain included.

On that unique cell the original priority-merge observable values equal the
selected outcomes. The final violation is exactly

    (a_i != b_j) OR ((NOT a_i) AND (v_i != w_j)) OR (m_i != n_j).

Every cell checks UNSAT of A AND P_ij AND that violation. The last comparison
is array inequality, not a finite sampled set of addresses. Mutual abort may
ignore return words, as the original checker does, but it must still preserve
all preceding caller-byte effects. Combining coverage and these UNSAT results
proves the original final all-input refinement formula. The separately retained
machine-memory and ABI obligations prevent a machine-only fault from being
hidden by a Core-derived guard or absent terminal outcome.

Guard overlap is not resolved by guessing a priority: the strategy refuses if
the extra uniqueness checks fail. This is a conservative proof-engine domain
restriction and is not itself evidence that the original merged refinement
property is false. Empty outcome sets, excessive counts, incomplete queries,
unknown results and exceeded shared budget produce no completed proof.

The implementation never sets a new deadline when entering a cell. Its fresh
solver instances receive only the remaining time from the same original
Theory deadline. The upper bound remains 60000 ms; adding cells cannot turn
timeout into success. Proof-source identity includes the partition builder.

No claim is made that this decomposition is faster, that Python or the entire
x86 semantics are kernel-proved, or that a successful mathematical receipt
authorizes loading/execution/model adoption. Real query qualification remains
unexecuted. Six-bit exhaustive and mocked controls check finite instances and
orchestration only.
