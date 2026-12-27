# Eight-byte unsigned pair select

`PairSelect8.all_inputs` covers all 12 literals, every 64-bit RDI, RSI and RAX, and both values of each initial flag CF and ZF. For each literal it proves the length is eight, the recognizer decodes the intended trace, and the full RAX result at RET equals the source selection and lies below 2³².

The indices in `body_<relation>_<direction>` use 0 through 5 for eq, ne, lt, le, gt, ge. Direction 0 selects the first argument when true and the second when false. Direction 1 swaps the choices. The source compares the arguments modulo 2³². The model interprets MOV to EAX, CMP of EDI minus ESI, and CMOVcc to EAX. CMP computes borrow from a widened difference and zero from 32-bit subtraction. A separate lemma checks the untaken CMOV with arbitrary prior RAX, so the preceding MOV cannot hide a missing zero extension.

## Replay

Run in this directory with Lean 4.19.0, commit `6caaee842e9495688c1567e78c0e68dbb96942aa`. Both files import only Init.

```sh
lean -DwarningAsError=true PairSelect8.lean
lean -DwarningAsError=true --run CheckPairSelect8.lean
```

The second command checks the compiler revision, a Lean string hash for accidental edits, and the exact axiom report. It requires each of four individually mutated proofs to fail first in the expected theorem. The recorded output is in `lean-check.txt`. The SHA-256 of `PairSelect8.lean` is `20687a884a522a3ac3489f57423534a287deaa1411af82ee22002338863b465a`.

## Scope

This standalone experiment assumes the modeled x86-64 instruction semantics and the SysV argument convention. It stops before RET reads the stack. It makes no claim about parsing, encoding, linking, loaded code, faults, execution time or deployment. Applying the result to an external symbol requires matching its complete bytes and extent to the literal for the same relation and direction. The check runs Lean only and never executes the byte lists.

## Rebuild and compare on Linux x86-64

The other commands below exercise a separate, fixed research path that does load generated functions. Use a trusted checkout, executable temporary storage, the repository's Lean binary, z3-solver 4.15.4.0, GNU ld 2.44, GCC and G++ 14.2 and Rust 1.90.0 on PATH. From this directory run

```sh
python3 -I -B test_encoder.py -v
python3 -I -B replay8.py "$(command -v lean)" > local-replay.json
cmp linked-replay.json local-replay.json
taskset -c 7 python3 -I -B measure8.py "$(command -v lean)" > local-measurement.json
```

Select an allowed CPU if CPU 7 is unavailable. The replay pins the model source, Lean executable and encoder ELF. Byte comparison also assumes matching host tools. Measurements are expected to vary.

The HIA fixture compiles only a two-byte relation and operand selector. The native test compares all twelve valid requests with the Core VM, which also checks every other two-byte request and short destinations. For every accepted program the host checks the Core shape, rebuilds the fixed-point compiler, runs its HIA encoder, matches the exact eight bytes to the checked Lean table, and links a zero-import shared object with GNU ld. The independent experimental checker reuses the closed ELF layout verifier, then uses a two-query bit-vector model of unsigned subtraction, flags and conditional move. It requires a nonempty domain and no disagreement on the full result word. A swapped predicate, reversed operands and truncation must fail. Loaded mappings and executable bytes are checked before and after native use. Each leaf runs 147 boundary probes. The recorded total is 1,764. The checked short profile grants no release authority. It does not extend the existing 32-byte Safe Core verifier, Worker, CLI or MCP profile.

## Performance observation

[Raw measurements](benchmark.json) cover one minimum function and three fresh build processes. Each process uses a distinct seed. The common C driver makes indirect calls for 65,536 pairs repeated 16 times, checks the results and rotates the four implementations over 24 rounds per distribution. Each implementation occupies each position six times. The shared host was also running other work. The clock includes loop and dispatch overhead. An initial experiment reusing one process across rebuilds hit the retained-loader-mapping rejection when a descriptor number was reused. Its samples were discarded. Each measured build now has a fresh loader and retains its descriptors. The same live mapping checks remain in force.

Each cell gives the median nanoseconds per call over all 72 rounds, followed by the median of the three per-build medians in parentheses. These are repeated observations on the same host.

| Leaf | Ordered pairs | Mixed pairs |
| --- | ---: | ---: |
| HIA 8 bytes | 1.3908 (1.3917) | 1.3878 (1.3862) |
| HIA 32 bytes | 1.4031 (1.4189) | 1.3853 (1.3849) |
| G++ | 1.3965 (1.3903) | 1.3905 (1.3878) |
| Rust | 1.3985 (1.3985) | 1.4074 (1.4074) |

Rebuilding the G++ and Rust libraries and matching their ELF digests to the timed artifacts gave eight-byte symbols in both cases. The HIA text is 75% shorter than the previous HIA leaf. Ranking depends on distribution and aggregation. Differences at this scale do not establish a stable speed advantage. Build cost fields exclude Lean checks. The timing comparison excludes search, compilation, proof, and installation, and establishes no end-to-end net gain.
