# HCL2 explicit v9 native object producer experiment

This separate research profile extends the original HCL1 producer to receive
canonical hia-asm.v1 syntax for primitive Core v9. It does not reinterpret
HCL1 input bytes, change the original producer, install an owner or select any
default path. The original HCL1 v8 backend already implements signed scalars
and optional allocation; its fixed v8 parser and word-memory schema state were
the relevant missing v9 interface. The existing Word64 workspace is a different
restricted object profile.

The generator reproduces the entire original HCL1 emitted source byte for byte,
then derives only four changed author functions: compile (schema state and v9
keyword), module_frame (distinct magic and version), module_namespace, and
module_finish (distinct HCL2 ELF flag). The native lowerer still owns the
actual output; no compiler limit changed. The complete new compiler has 120
functions, 1,448 blocks and 7,646 operations, versus 120/1,448/7,643 original.

The result is intentionally a Direct-built native compiler experiment;
neither matching cold G3 nor a new installed compiler image has been qualified.
This stage produces ET_REL objects, and does not execute those targets.

## Reproduce

Run from an independent reviewed exact source checkout containing the source
hashes recorded in derivation.json (integrated Hepta #1441,
7703495b38f04d1b550bad4750f51b1e892e8693). The historical generator rejects
the repaired HCL1 author/source before emitting or replacing any experiment
artifact. The integrated tree retains the separately repaired HCL1 and the
already-derived fixed HCL2 source; do not regenerate this historical
pre-repair pair from the repaired HCL1 tree:

```sh
python3 -B generate.py /absolute/path/to/Hepta
python3 -B qualify_producer.py /absolute/path/to/Hepta /absolute/new/private/fixture
```

The original HCL1 and derived HCL2 producers are actually Direct-compiled
and sealed-loaded. Four new target objects bind the entire typed symbol list
and relevant relocation: signed i64 identity, v9 LE/BE word memory, optional
allocation and drop, and one typed external call. The original signed scalar v8
positive was reproduced by the original producer; original HCL1 v9 source and
new frame are actually refused. The new producer refuses the old frame, v8
source under new v9 framing, and wrong protocol version. Eight short output/
workspace controls leave caller output unchanged. All retained input and canary
checks passed; short-workspace diagnostics that have not initialized scratch
remain recorded as sentinel values, not semantic reason codes.

Further work: a distinct HCL2 linker, complete linked executable/ABI and
selected target behavior qualification, large real module composition,
per-operation proof, exact cold G3 and installed/ordinary runtime gates. The
presence of object proof/checks is not a whole-program safety theorem.
