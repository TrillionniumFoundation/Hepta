# Reachable program beyond the monolithic function and operation limits

The separate `run_scale_experiment.py` observation executes a HIA program with
**140 functions, 140 blocks and 10,296 operations**. All 140 functions are
reachable from the three-resource `f0`, and all participate in each measured
execution. The actual native graph, frontend, producer and linker are the four
HIA owners rebuilt by the linked compiler in the preceding experiment.

The program exceeds both the old monolithic 128-function and 8,192-operation
limits. Its four modules stay within those original limits. No existing fixed
compiler fixture, selector, production path or per-module capacity changes.

## Observable computation

`scale_fixture.py` builds an unsigned wrapping-mix chain. `f0` reads one input
byte, calls `f1`, writes the result's low byte to the output, records its own
workspace marker, and returns the low 32 bits. Helpers `f1` through `f139` each
perform 17 rounds of state-dependent XOR and wrapping addition before calling
the next helper. Each helper writes a marker to its own workspace byte before
that call. The final helper returns the transformed state.

For helper index `i` and round `j`, the independent mathematical oracle uses
the recurrence below, with all state arithmetic modulo `2^64`:

```text
key   = (0x9e3779b97f4a7c15 * (i + 1) + 2*j + 1) mod 2^64
delta = (0xd1b54a32d192ed03 XOR (i << 32)
         XOR (j * 0x94d049bb133111eb)) mod 2^64
state = ((state XOR key) + delta) mod 2^64
```

Every intermediate state feeds the next operation and eventually the returned
value. There are exactly 139 calls, one closed block per function and no
unreachable functions or dummy no-op blocks. Each helper's marker is
`(local_state OR 128) AND 255`, making every expected marker nonzero while
retaining seven state bits. A marker is an execution witness for this fixture,
not a full machine trace or formal coverage proof. Two inputs can share marker
bytes; the complete `u32` return and output byte are checked separately.

Four native executions agree with the independent recurrence for the complete
return, output and all 140 workspace bytes:

| Input byte | Native `u32` result | Output byte | Correct nonzero markers |
| ---: | ---: | --- | ---: |
| 0 | 1,147,196,983 | `37` | 140 |
| 1 | 2,773,452,224 | `c0` | 140 |
| 127 | 2,606,446,642 | `32` | 140 |
| 255 | 1,852,761,266 | `b2` | 140 |

The mathematical oracle does not inspect emitted machine bytes, source Core
operations or producer receipts. An additional purely mathematical check
removes each helper's mixing in turn. Removing **each of the 139 helpers**
changes the final `u32` result on **all four** measured inputs. That check makes
zero native calls and compiles no source variants; the script and every result
are retained in the archive. Core was statically admitted, but no Core VM
execution is claimed at this borrowed-buffer public boundary.

## Actual module and machine products

| Module | Local functions | Imports | Function records | Operations | Native packet bytes | Object bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `compiler_part_0` | 34 | 0 | 34 | 2,515 | 105,336 | 57,088 |
| `compiler_part_1` | 34 | 1 | 35 | 2,516 | 105,461 | 57,264 |
| `compiler_part_2` | 34 | 1 | 35 | 2,516 | 105,474 | 57,264 |
| `compiler_part_3` | 38 | 1 | 39 | 2,749 | 115,231 | 62,760 |

The whole admitted Core SHA-256 is
`f1c6a580f96e6ef223bcee8a3c476452ee3409343bcead8de0cf752743144afa`.
The native graph resolves all three imports and 139 call targets, preserving
every original function body. Whole-Core verification runs again after native
resolution and before the first frontend/producer call. Each native frontend
packet equals its independently framed module bytes.

The linked ELF is 233,472 bytes with SHA-256
`0b4895db71b9f448a8340522ab30bf8e280c7a52655e54161695f7c5c5952b4a`.
Its descriptor-bearing payload is 233,728 bytes. The declared v5 public wrapper
is at offset 231,390 and has the same readbuf/two-mutbuf/u32 contract as the
compiler experiment. The ordinary owned adapter checks the full C status,
zero-extended result, disjoint actual backings, immutable source/slots/RX and
complete guarded buffers. The parent checks physical storage identity and
bytes only after owner cleanup observes `ECHILD`.

## Negative controls preserve the old boundaries

Three native graph controls reject a missing import owner, a private import
and a dependency cycle in otherwise unused modules. The native object producer
also rejects all three independently framed controls below, returning
`0xffffffff` with the entire output preimage untouched:

| Control | Functions | Operations | Other relevant extent | Observed workspace error |
| --- | ---: | ---: | --- | ---: |
| Duplicate exclusive mutable argument | 2 | 3 | 558-byte packet; also rejected by whole Core with `E_HIA_LOAN` | 16 |
| Function cap only | 140 | 1,956 | 88,836-byte packet; operations below 8,192 | 2 |
| Operation cap only | 112 | 9,112 | 380,208-byte packet; functions below 128 | 54 |

The successful observation made **20 actual HIA native invocations**: ten for
the successful graph/four frontends/four producers/linker, three graph
refusals, three object refusals and four executions of the linked program.
It retained the 20-second wall deadline, 10-second CPU limit, three-second
cleanup allowance, 1 MiB compiler buffers and every per-module count limit.

An initial static preflight used provisional `int.or`/`int.xor` spellings and
was rejected before any native invocation. They were corrected to the actual
`bit.or`/`bit.xor` opcodes. The archive records that preparation failure; the
first native batch then passed with 47 source pins.

## Reproduction and scope

After a successful complete backend-owner reproduction, run from this checkout
with the same explicit v4/v5 output-directory environment:

```bash
python3 -B experiments/hia_compiler_modules_v5/run_scale_experiment.py \
  --owners /absolute/path/to/owner-reproduction/native \
  --output /absolute/path/to/fresh-scale-observation
```

The input `--owners` is a completed source-bound experiment with its actual
four owner image files, not an unqualified path to arbitrary executable bytes.
The full literal generated HIA, Core/workspace JSON, graph facts/results,
packets, objects, image/descriptor, guarded storage, native owner records and
mathematical contribution script are in the archive identified by
`scale_140_evidence.json`. That archive also includes the earlier backend
reproduction and complete compiler recovery archives unchanged.

This establishes an actual larger **composed program** under the existing
module interfaces. It does not raise the monolithic limits, prove arbitrary
programs or partitions, demonstrate more than 1,536 total CFG blocks, eliminate
the Python whole-Core gate/controller, satisfy the complete cold release gate,
establish all-input machine refinement, activate production, or show a speed
advantage over optimized Rust/C++.
