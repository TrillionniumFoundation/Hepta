# Opt-in direct x86-64 lowering for read-only HIA leaves

The register backend was **2.257× faster on 411 Hepta files and 2.258×
faster on 239 hepta-runtime programs** than the ordinary emitter using
the same source, Core and underlying v5 plan. It beat the conventional
Rust and C++ counters on these inputs. Rust and C++ implementations
with the same mixed-word and attribute strategy remained faster by
approximately 20%.

## Results

Median wall time per complete sweep in milliseconds. Each process
contributes its median from six balanced Williams blocks. Each table
cell is the median across six single-CPU processes.

| Native counter | Hepta | hepta-runtime |
|---|---:|---:|
| HIA, ordinary v5 | 98.935 | 69.035 |
| HIA, register profile | 43.789 | 30.775 |
| Conventional Rust | 77.717 | 55.678 |
| Conventional C++ | 64.183 | 46.315 |
| Mixed-word Rust | 36.182 | 24.992 |
| Mixed-word C++ | 36.670 | 25.219 |

Paired ratios divide times in the same block before taking the two
medians. The register profile won against ordinary v5 in all 72 blocks.
On the historical corpus it trailed mixed-word Rust in 33 of 36 blocks
and mixed-word C++ in 34. On the runtime corpus those counts were 32
and 33. The spread of runtime process medians for the ordinary/register
ratio was 2.070 to 2.962. The historical range was 2.224 to 2.311.

| Paired ratio | Hepta | hepta-runtime |
|---|---:|---:|
| Ordinary HIA / register HIA | 2.2574 | 2.2583 |
| Register HIA / conventional Rust | 0.5674 | 0.5397 |
| Register HIA / conventional C++ | 0.6845 | 0.6532 |
| Register HIA / mixed Rust | 1.2084 | 1.2160 |
| Register HIA / mixed C++ | 1.1966 | 1.1990 |

[Raw results](results/measurements.json) contain all 432 wall and
thread CPU samples, image and source identities, linker commands,
paired statistics and static instruction counts. The host was an Intel
Xeon Platinum 8573C on logical CPU 8. Both Rust 1.95.0 opt-level 3 and
G++ 14.2 -O3 target generic x86-64.

## What changed

[hia_read_leaf_machine.py](../../hepta/hia_read_leaf_machine.py)
exposes a separate `emit_read_leaf_machine` API. Its scope is one
verified primitive v9 function taking one read-only buffer and
returning one u32. The API first requires a successful ordinary v5
build. It accepts only the enumerated unsigned, boolean, wrapping
cast, read and checked-shift operations. The profile excludes
returning calls, stores, allocation, installed native owners and mutable
resources. The standard verifier, plan versions, ordinary emitter,
byte wrapper and publication path are unchanged. The result has a
separate type and profile and has no standard release authorization.

[agent_plan.py](agent_plan.py) supplies the new choices as ordinary
data. The [measured plan](results/plan.json) contains the earlier v5
plan unchanged, 58 supplementary assignments and 154 requests for an
instruction to overwrite its first input. The backend validates each
request. It never accepts instruction bytes from the plan.

- Four caller-clobbered registers are available after the prologue has
  consumed the input and output pointers. Their lifetimes are checked
  backwards in each closed block, including dead writes and terminators.
  The v5 frame and all its saved-register locations remain reserved.
- A two-address operation may reuse the first operand only at its final
  use. The emitter renames later assignments in the block by permutation
  and independently replays the physical source of each use.
- Register operands feed the reviewed x86-64 encoder directly. Small
  literals can use immediate operations and a wrapping product by a
  literal power of two can use a shift with canonical narrowing.
  A checked shift uses an immediate only for a statically in-range
  count. Dynamic and out-of-range shifts keep the original trap checks.
  The ordinary load guards run before each byte or word access.
- Each edge is a parallel copy of actual register or frame locations.
  Identity moves disappear, cycles use one reserved register, and a
  separate token replay checks every destination against its original
  source before encoding. An additional scratch register handles
  memory-to-memory transfers.

| Static measure | Ordinary v5 | Register profile |
|---|---:|---:|
| Text bytes | 15,738 | 6,903 |
| Frame bytes | 1,392 | 1,392 |
| Clean eight-byte back edge, instructions | 302 | 117 |
| Register copies in that path | 144 | 20 |
| Frame references in that path | 61 | 11 |

The [disassembly counter](../hia_token_transfer/loop.py) inspects a
single successful iteration with another eight bytes remaining.
These static counts do not estimate execution frequency or cycles.

## Controls and limits

The [existing transfer protocol](../hia_token_transfer/README.md)
defines the grammar including the star marker, numeric ABI statuses,
full input selection and competitor implementations. This run pins
the same 50,109,325 historical bytes and 34,398,623 runtime bytes.
The runtime cohort was previously measured. It is a locked external
replication, with 40.2% of normalized eight-line windows shared between
the selected runtime files and historical files. Development compared
placement options on every eighth historical input. The
[local lock](freeze.json) predates the final two-population measurement
and has no independent timestamp.

The candidate object and ordinary HIA object have the same entry name.
[compare.py](compare.py) renames only the candidate symbol for the
single executable and checks that the extracted text is byte-identical.
Seven distinct linked entry addresses are required. The corrected
bootstrap counter participates only in checks. All native outputs must
match Python on the 411 historical files, all 787 runtime files,
107,055 additional cases and six ABI guards.

[canary.c](canary.c) makes 1,545 calls across read-only pages placed
between inaccessible pages and checks live RBX and R12 through R15.
[Unit tests](../../tests/test_hia_read_leaf_machine.py) include all
5,040 permutations of seven locations with fanout, stack and register
cycles, high-bit masks, narrow wrapping, invalid ties and plans, and
child-process checks for aborting reads and shifts. These are finite
controls. End-to-end machine-code refinement and general performance
dominance remain open.

## Reproduction

Use the frozen toolchain and both histories from the transfer experiment.
The benchmark stages the new module next to the pinned producer in a
temporary directory. From the repository root run the following commands.

```sh
python -B -m unittest tests.test_hia_read_leaf_machine
cd experiments/hia_read_leaf
python -I -B compare.py --runtime ../../../hepta-runtime --output results --replay
python -I -B compare.py --runtime ../../../hepta-runtime --output fresh-results
```

Use `--rustc` for an absolute compiler path and `--hepta` for another
checkout with the corrected lexer commit if needed. Replay recompiles,
verifies all inputs and both populations, and recomputes statistics
from the retained samples. The final command collects new timings.
