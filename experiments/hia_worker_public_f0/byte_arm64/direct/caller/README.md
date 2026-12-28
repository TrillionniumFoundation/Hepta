# AArch64 direct entry and output loop

This check composes the [function-body validator](../PROOF.md) with a
separate model of the actual ELF header and startup code. It accepts the
Linux AArch64 direct byte-graph profile only. The original validation API and
its recorded scope are unchanged.

## Result

Two independently saved sets of 62 direct-compiler images reproduced the
same [report](entry.json). Each set contains 15,872 distinct program and
input pairs. Replay rechecks 1,037 body obligations and the body validator's
shared frame lemmas. The same 20 entry words occur in every image. The
entry validator checks 12 grouped assertions over symbolic register and
memory values, with six satisfiability witnesses for the assumptions.

| Observation per replay | Result |
| --- | ---: |
| Emulated runs with intercepted SVCs | 499 |
| Observed body calls and returns | 127,744 |
| Observed single-byte output stores | 127,744 |
| Maximum caller plus body stack bound | 768 bytes |
| Directed refusals | 28 |
| Single-bit changes rejected separately in unit tests | 2,048 |

## What the proof covers

The first 256 bytes contain a 64-byte ELF64 header, two 56-byte program
headers, and an 80-byte caller. The parser checks the complete header fields
and requires a sectionless ET_EXEC, one read-execute segment covering the
file, a non-executable GNU stack request and the aligned entry at file
offset 176. The segment size is specific to each file. The new caller
checks run before the body validator’s separate fixed-prefix match.

The decoder constrains opcode and register fields and reads actual
immediates, conditions and signed displacements. Let T be the aligned
initial SP and S = T − 256. For iteration i the invariant requires X19 = i,
X20 = S + i, and output positions below i to contain the corresponding
results. The proof follows the call to file offset 256 with a link back to
196, the post-index byte store, counter update and conditional back edge.
For an arbitrary watched position it checks the updated prefix and the
preservation of all other bytes. The remaining count 256 − i decreases by
one. The branch returns to 188 for inputs 0 through 254 and proceeds to
212 after input 255.

The caller model treats the callee as an arbitrary deterministic u8 function.
For the combined check, `entryproof.verify_program(program, image)` calls
`a64proof.verify_program` on those same immutable bytes and an independently
readmitted v9 graph. It requires the exact body validator revision, the
existing frame and return checks, and a decoded register subset preserving
X19 and X20. In contrast, `check_caller(image)` alone is conditional on that
callee contract. It can accept a changed body and does not establish its
correctness. The directed controls explicitly check this distinction.

The stack assumption is a writable region disjoint from the code with room
for the output and the applicable 128-byte callee frames. Each body return
restores SP to S. The caller has no per-iteration stack drift. At the exit
request SP is **still 256 bytes below T**. This process entry never deallocates
its output buffer or returns to a caller. The largest observed bound includes
four 128-byte frames and the 256-byte output.

## Syscall boundary

The model assumes ordinary little-endian AArch64 integer semantics, immutable
code, no faults or interference, a returning write boundary, and a
non-returning exit boundary. It checks one request for write(1, S, 256).
The returned X0 is an arbitrary 64-bit word. Exactly 256 produces an exit
request with status zero. Any other return produces status one, with no
retry. For an ordinary successful count in 0 through 256, the corresponding
prefix of the supplied buffer has the expected values. Delivery of those
bytes outside the process is an OS assumption. The dormant last two words
would set status two and branch to the exit setup. Normal control never
reaches them under the exit assumption.

Unicorn 2.1.4 independently traps the two SVCs. Each image receives modeled
write results 256, 255, 1, 0, −1, −4, −4095 and 257. The identity case also
receives −4096 and both signed 64-bit extremes. Values outside the ordinary
write range test instruction behavior only. Hooks inspect argument and
return registers on every iteration, the exact stores and final output
against freshly interpreted Core values, and accesses below the allowed
stack region. No host writes or exits are performed on behalf of an image.

The static negative path changes header fields and every caller instruction
before the old prefix check. Nineteen caller mutations produce Z3
counterexamples and one fails instruction decoding. Seven further mutations
fail ELF parsing and one changes only a callee literal. The unit test
mutates each bit of a real 256-byte prefix individually.

## Reproduction

Use Python with the checkout's verification dependencies, Z3 4.15.4 and
Unicorn 2.1.4. Set IMAGES to a private output directory produced by
[the direct rebuild](../rebuild.py), containing the 62 original triples of
ELF files, normalized records and outputs. From the Hepta checkout root run

```sh
set -eu
D=experiments/hia_worker_public_f0/byte_arm64/direct/caller
OUT=$(mktemp -d)
python3 -B "$D/replay_entry.py" --images "$IMAGES" > "$OUT/entry.json"
python3 -B "$D/test_entryproof.py" -v --replay "$OUT/entry.json"
```

The trusted base includes the normalizer, hand-written decoders, proof
composition, Python and Z3. The report records solver outcomes and emulation
checks. It contains no independently checked proof certificate. Kernel,
loader, hardware, abnormal syscall termination and general source
normalization remain outside the result. No execution or deployment
permission follows from this check.
