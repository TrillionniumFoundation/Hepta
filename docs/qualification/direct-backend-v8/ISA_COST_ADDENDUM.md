# Actual loaded ISA and per-arm cost observer

This successor keeps the registered v8 source protocol, six references, original
driver, order, lengths, 828 cases, 17,388 samples and all deadlines unchanged.
It adds a required observation before any measurement. No feature mask, tunable,
compiler optimization, libc implementation, or input layout is substituted.

The observer starts at the explicitly selected kernel exports, walks direct
branches and calls, and resolves memory imports through the actual loaded ELF
GOT. This includes the symbol version and IFUNC selected by RTLD_NOW, rather than
assuming that a global lookup of `memcpy` identifies every library binding. Each
visited instruction must match the original file and the actual RX mapping.
GNU objdump decodes instructions, and GNU as checks the declared x86-64-v3
features. Raw EVEX/XOP encodings are separately refused so an equivalent VEX
spelling cannot conceal an AVX512 encoding. Unknown indirect transfers or imports
refuse the observation; they are not dropped from the denominator.

The exact `F3 0F 1E FA` ENDBR64 landing pad is recorded separately as a backwards
compatible NOP. Intel's [processor documentation](https://cdrdv2-public.intel.com/655258/655258-011.pdf#page=41)
specifies this NOP behavior on legacy processors. This does not permit other CET
instructions or require a CET-enabled runtime.

The scope is the selected valid-input kernel call closure in the independent
validation process. The frozen references' invalid-input `abort` path is an
explicit non-returning boundary. Loader/startup and unrelated library code are
outside the observation. The untouched timing driver runs in separate fresh
processes with the registered affinity, environment, and pinned dependencies;
the result does not claim to trace all timed processes.

A call to the abort boundary is recognized only through a bounded, straight
forwarding chain and its actual loaded GOT binding. Only NOPs, exact frame setup,
and declared direct or same-image relative transfers are allowed in that chain.
Its lexical successor is unreachable. Ordinary callees retain their return edge, and an
unknown register jump is still refused. Native controls distinguish an abort
call followed by unreachable EVEX bytes from a returning call followed by
reachable EVEX bytes, and distinguish Rust's nested abort frames from a
conditional callee that can return.

Statically declared `R_X86_64_RELATIVE` pointers used by Rust are also followed,
only when the actual pointer equals the loaded image base plus the exact ELF
addend and resolves back to that same image. Their target instructions receive
the same byte and ISA checks. Mutated pointers, undeclared pointer slots, and
out-of-profile targets are refused by separate actual native controls.

Actual build/proof, loaded-code/ISA, untimed validation, complete measurement
commands, and fsynced artifact-copy costs are partitioned by arm. Shared observer
costs remain separate. HIA build and proof retain their combined measured cost
when no independent split is available. Package installation, service restart,
rollback, and model calls are explicitly not executed by this kernel experiment.
Assistant authoring/research and pre-existing environment preparation costs are
unknown. None of these missing costs is entered as zero, and the result remains
ineligible for an all-in Agent cost claim.

## Commands

Use the exact committed source and the registered host with AVX2 and no AVX512.
The full campaign still owns every command for at most 120 seconds plus 3 seconds
of cleanup and owns the complete experiment for at most 7,200 seconds.

```sh
python -B -m unittest discover -s tests -p test_hia_benchmark_isa_audit.py -v
python -B tools/benchmark_hia_matched_isa_v8.py --plan-only
python -B tools/benchmark_hia_matched_isa_v8.py --output /absolute/new/output \
  --cpu REGISTERED_CPU --expected-head EXACT_COMMIT
```

The native controls include real AVX2 and backward branches; true versioned
IFUNC selection; refusal of an actually selected AVX512 IFUNC; raw EVEX, SHA and
RTM refusals; an unknown indirect transfer; an unregistered import; and a changed
actual loaded instruction. No performance sample is used by these controls.
Source registration and component controls do not substitute for the full
828-case result. Original v7 remains its separate 2,281-case/47,901-sample gate.
