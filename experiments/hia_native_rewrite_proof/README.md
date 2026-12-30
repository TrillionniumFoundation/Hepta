# Checking an Agent rewrite through native assembly and the final ELF

An agent proposes [one addition](after.hepta) in place of [two additions](before.hepta).
The two constants 14 and 37 combine to 51 because both operations use wrapping
8-bit arithmetic. This example keeps the type, export and arithmetic mode visible.

[The checker](check.py) accepts a pair of HIA assembly files. Each must describe
one explicitly exported straight-line primitive v8 function from the existing
pure unsigned byte profile. Module and public names must agree. The agent picks
both programs. The checker makes no choice about speed or deployment.

1. Admit the original sources independently. Compare the selected functions
   through the v8 leaf translation checker, including its reverified v7 projection.
   Stop before machine emission for a difference, an unknown result or a refusal.
2. Copy the pinned ELF-profile native stdio assembler into a private directory.
   With an empty PATH, assemble the supplied text and separately compile canonical
   Core. Require the two actual objects to match for each program.
3. Use GNU ld to link each object to a temporary shared library. The independent
   verifier consumes the exact object and final library and checks the complete
   body and wrapper. It checks that the caller precondition is satisfiable, then
   checks memory bounds, SysV preservation, modeled termination and the observable
   result. Both validations must complete. No submitted target is loaded or run.

## Replay

Use a trusted Linux x86-64 checkout with GNU binutils and z3-solver 4.15.4.0.
The [three-generation rebuild](../hia_m3_agent/standalone.sh) produces the
ELF-profile executable under `private/g3/elf`. Another route is the
[native stdio builder](../../docs/HIA_AGENT_STDIO_NATIVE.md) with
`--output-profile elf` on the corresponding cold-qualified compiler. The
executable must have SHA-256
`856609eaee76c54f2e11013c2853db5398c25b3525ae1d5f90a3d8e0fcef71ec`.
A different digest requires a separate review.

```sh
export G3_ELF=/absolute/private/g3/elf
D=experiments/hia_native_rewrite_proof
python -I -B "$D/check.py" --agent "$G3_ELF"
python -I -B "$D/test_check.py" -v
```

To check another proposal, pass `--before` and `--after`. The JSON response
retains the relation, individual proofs and source and artifact digests.
Exit 0 requires status `validated`. A disproved or unknown equivalence returns
1. A refused build or check returns a nonzero exit. No receipt is reused.

The example reduced the verified text from 172 to 146 bytes, including each
public wrapper. Changing 51 to 52 produced a counterexample at input zero.
These byte counts give no timing result. Python admission, the Core projection,
the independent x86/ELF model, the solver, the caller and loader contracts
remain assumptions. The check runs locally in a trusted development setting.
It provides neither a service sandbox nor an activation policy.
