# Retain Safe Core solver diagnostics before the deadline gate

The validator previously saved a solver's result and then checked its shared
deadline before reading `reason_unknown()`. When the final query exhausted the
deadline, its retained report contained `unknown` and the generic deadline
failure, but not the solver's own reason.

This change records two additional fields on each obligation:

- `solver_timeout_ms`: the timeout actually passed to that solver, computed
  using the original remaining-total-deadline formula.
- `reason_unknown`: the solver's reason captured immediately after an UNKNOWN
  result, or JSON null for other results.

`elapsed_seconds` still measures the solver check, before diagnostic retrieval.
The original deadline check follows result retention and still rejects late
answers. An UNKNOWN never satisfies a required proof. A late UNSAT cannot become
success. SAT counterexamples, all five proof obligations, input domains, source
identity checks, and total validation timeout limits remain unchanged. The
subsequent UNKNOWN error uses the already captured reason rather than retrieving
it a second time.

## Qualification

Base source: `TrillionniumFoundation/Hepta` commit
`85ecbe0aa65c837b9a21e2945b0444418e281a57`.

The patch is nine added and three removed lines in
`hepta/hia_safe_core.py`. Its source SHA256 is
`b7b107bc1ae0d90d1ced3c7ff1f50cc79200863f0ec27ed3edbd6172c977508e`.
All other top-level functions/classes retain identical ASTs. The obligation
inventory and nested `check_deadline()` AST are unchanged.

`tests/test_hia_safe_core_observability.py` exercises the real validation control
flow with mocked model construction and solver responses. It does not invoke
Z3, compile or load machine code, or evaluate any neural model.

The final seven controls cover:

1. UNKNOWN at the shared deadline retains its reason in both the exception's
   validation report and the saved result file.
2. UNKNOWN before the deadline remains rejected and retrieves its reason once.
3. A late UNSAT remains rejected.
4. The expected SAT/UNSAT result sequence before the deadline still succeeds.
5. A SAT violation retains the fixture counterexample and remains refuted.
6. An already expired deadline starts no solver query.
7. Recorded and applied query timeouts decrease with the same shared budget:
   1000, 875, 750, 625, then 500 milliseconds in the deterministic fixture clock.

The exact final test file passed all seven controls. Earlier six-case and
one-case development checks are retained separately; total mocked case
executions were 14, not seven. The three result JSON files preserve their actual
process timings and source identities. These are unit/control-flow checks, not
new all-input machine-refinement proofs or measurements of a real SMT solver.

## Deployment and evidence boundary

No installed checker was changed. Existing UNKNOWN proof results are retained
unchanged and cannot be reclassified using this patch. A future installed build
will have a new checker source identity and requires its own release and
verification process. This change grants no execution or adoption authority.
