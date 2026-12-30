# One Core program, two verified x86-64 images

The example computes `(x + 7) mod 256` on a single unsigned byte. It imports
one `hia-asm.v2` source as Core v8. The client explicitly chooses a v5 machine
plan for the same Core digest, placing the argument and constant in `r8` and
`r9`, selecting short immediates when exact and compacting the stack frame.
The direct backend emits the canonical and planned objects. GNU ld produces
the two shared libraries. GNU size measures their `.text` sections.

## Reproduce

Run from the Hepta root on Linux x86-64 with GNU binutils on PATH. The
[recorded run](observed.json) used the Hepta implementation at
[`632c7a9`](https://github.com/TrillionniumFoundation/Hepta/commit/632c7a928a762b2de842fed56f4d658ad07ff675),
Python 3.12.16, binutils 2.44 and the dependencies below. Use an environment
without optional Worker or native helper selections.

```sh
python -m pip install jsonschema==4.26.0 z3-solver==4.15.4.0
python -I -B experiments/hia_agent_plan_comparison/compare.py
```

The client uses the in-process HIA service. It reads the issued manifest,
checks the plan, verifies both final ELF images, evaluates both against
all 256 inputs and attempts adoption only in a temporary private store.
The store and binaries are discarded on exit. Standard output contains a
summary with the actual source, plan, installation identities, object and
image hashes, solver outcomes, costs and adoption result. The summary
cannot authorize a later load or deployment.

## Recorded comparison

| Observation | Canonical | Explicit v5 |
| --- | ---: | ---: |
| Stack frame in bytes | 96 | 80 |
| Executable `.text` in bytes | 197 | 170 |
| Full shared library in bytes | 13,720 | 13,720 |
| Correct native return values | 256/256 | 256/256 |

The frozen metric is full artifact size. ELF layout absorbs the 27-byte
code saving, so the comparison reports `unchanged`. The objective admits
a tie while requiring established net benefit. The model and discovery
costs remain unknown. Adoption returns `E_HIA_COST_INCOMPLETE` and the
fresh slot stays absent. The two images carry distinct machine proofs.
Each checks a satisfiable caller contract and four unsatisfiable violation
queries in the independent scalar model. The conditional plan check and
the same-producer encoding check each have narrower scope.

This scripted experiment does not measure latency gains, model learning,
search profitability, Rust MCP transport or a deployed Worker. The checker
assumes its scalar instruction model, ELF reader, solver, loader and caller
contract. See the [Agent proof contract](../../docs/HIA_AGENT_PROOF_RESULTS.md).
