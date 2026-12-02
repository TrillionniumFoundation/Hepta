# Native scalar liveness in the cold seed backend

The `cold-endian-shift` backend now omits a virtual-register store only when
the next nonconstant scalar operation consumes the value through its existing
RAX forwarding path and the stored value is dead on every subsequent control
flow path. The implementation is an ordinary HIA source module authored by
`tools/hia_seed_scalar_liveness.py`. It runs in the native backend, including
when that backend compiles itself. It does not recognize SHA source text,
instruction hashes, instruction numbers, or particular input programs.

## Why this change is needed

The exact common source candidate `123097b282009b2b70717dd12dfdfaba7e2a16cc`
passed its original seven-stage source construction. Its independent complete
cold run still exhausted the original 180-second work limit. The failed
[verified run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/46923183115/job/143610340487)
recorded 180,000,056,074 ns of work, 29 completed qualification archives and an
empty modified-chain archive. Artifact `15628593132` is 302,588,957 bytes with
SHA-256 `90ecff2e3e6f6cfbf74ad83bf90103d4d0f0e36a8d2e0d17611d21e13312d298`.

Repeated native SHA computation is part of the real qualification driver and
archive path. The existing scalar cache already forwards a result in RAX to
a following eligible operation. It nevertheless stores that result to its
virtual-register stack slot. This change eliminates the store when bounded
control-flow analysis establishes that no later instruction needs the stored
value. Every hash, archive policy, source custody comparison, scalar operation,
trap, resource operation, and original admission check remains in place.

## Conservative analysis and fallback

The pass builds basic blocks at function entries, edge targets, and after
terminators. It computes backward may-liveness to a fixed point. Both branch
successors and fallthrough paths contribute live inputs. Edge argument sources
are uses; edge destinations are deliberately not killed. Calls and resource
operations use their inputs and kill their outputs. All three scalar operand
fields count as uses, including fields that an individual opcode does not read.
This is conservative and remains within the original scalar admission bounds.

A store can be omitted only for a scalar producer and a consumer in the same
basic block, separated by at most eight constant instructions. An intervening
constant must not overwrite the producer's slot. The consumer must use that
slot through the original RAX path, and its other operands must not require the
missing stack value. The right-operand case is restricted to the exact
commutative operations supported by that existing forwarding path. The normal
cache metadata update remains after the omitted store.

Analysis uses disjoint storage within the original 1 MiB workspace. It retains
the original limits of 128 functions, 2,048 virtual registers, and 16,384
instructions. A function with more than 128 blocks, an unsupported terminal
shape, failure to converge in 128 rounds, or exhaustion of the fixed 131,072
unit optimizer work budget retains the original stores. Exhaustion during
the marking pass clears all marks for that function, including partial-byte
bitmap boundaries shared with another function. These are optimization limits;
they do not reject a program admitted by the original backend.

The author pins its complete input program by SHA-256 and checks an exact AST
inverse: removing the added helpers and the two conditional store sites recovers
the original emitter. `word_program()` retains the preceding word-read stage
for its independent original qualification. `program()` is the current complete
production backend and emits the checked-in HIA source.

## Executed component evidence

Both the initial component run and the run after integration into the real
author completed successfully. Generated control inputs, native outputs, source
pins, observations, and reports are in the companion evidence archive. The
unchanged 1,880-file corpus is identified by the exact common source commit and
its frozen source contract; it is not copied into this component archive.

| Check | Actual result |
| --- | --- |
| Numeric, CFG, calls, resources, branches, loops, and fallback controls | 921 passed; includes 10 observed SIGILL cases |
| Original admission refusals | 10 passed with identical original/current outcomes |
| Complete borrowed-buffer allocations, aliases, bounds, partial writes, and traps | 439 passed |
| Compiler construction from the original four roots | B1 built without the target or a successor compiler |
| Compiler fixed point | B2 and B3 are byte identical, 127,935 bytes |
| B1/B2 compilation of all 921 control programs | Complete machine output, eligibility bitmap, and remaining optimizer budget agree |
| Common candidate source corpus | 1,880 files; 339,813,328 bytes; 10,000 complete SHA state/output/return comparisons passed against the original and `hashlib` |
| Retained word-read qualification | 49 entry programs, 35 refusal controls, 5 actual source inputs, 50 repeated native emissions, and 2,378 complete-allocation controls passed |
| Original preseed | 14 sources, all 53 native calls passed; the six unreplaced roots retain their original hashes |
| Native source preparation | 1,881 inputs, 60 phases, 479,882 nodes; both serializations identical; all 13 asset and both gate checks passed |
| Source and packaging checks | 30 backend/source tests and 5 installed-resource source tests passed |

The compiler fixed-point SHA-256 is
`4b75c2a92792b0ff3804a8db1fbe5c4fa9db8e7c7fca9ce463dbdbb567a9f006`.
The fast SHA image shrinks from 36,107 to 34,196 bytes. The complete dispatch
image shrinks from 100,784 to 98,873 bytes, SHA-256
`00df3a35430b7cf859a14631c4bd3790bef111df9827da8bc5cae925d218a594`.
The alias dispatcher and complete alias-safe fallback are byte identical.

The original source corpus comparison used 7.571031805 CPU seconds with the
original image and 5.647972912 CPU seconds with the new image. This measures
that actual component workload, not the complete build or deployment cost.

## Actual archive comparison

The diagnostic archive comparison uses the exact failed candidate's original
47,833,512-byte signed journal, original 22,544-node plan, and original archive
policy. A fresh build of that policy and packer reproduces the original archive
executable exactly. The second executable changes only its independently
source-derived SHA component. Each trial uses a fresh, explicitly diagnostic
request and driver receipt. Their full original bytes are retained.

| Alternating pair | Original wall seconds | Current wall seconds |
| --- | ---: | ---: |
| 1 | 7.403901021 | 5.531157831 |
| 2 | 7.523533853 | 5.673642129 |
| 3 | 7.388595784 | 5.654226534 |

The median paired wall ratio is 0.7541193061; the CPU ratio is 0.7545561499.
All six resulting 47,833,752-byte archives are byte identical to the original
CI archive, SHA-256
`d96629af7044cd0ff0640dbd940047ffc93b806c6c6438e3ef729663b0fbc762`.
All six full output receipts agree and every stderr is empty. The original
diagnostic 30-second CPU, 256 MiB address-space, 35-second child wall, and
180-second request deadline remain unchanged. This experiment establishes a
gain in the actual archive path; it does not establish a whole-cold pass.

## Source authority and release boundary

The native source authority remains the same 1,881 paths. The only changed
native leaf is the existing `seed_cold_endian_shift_backend.hepta`; the native
source contract is regenerated by the original native producer, then executed
again against its new self-capture. The resulting contract is 369,426 bytes,
SHA-256 `ff033e306824ac8b9aa21ab95ca43faa1329686f5abbe234ad2bbca2adf0a3f2`.
The full original preparation independently reproduces that contract.

The source manifest remains 188,196 bytes; its new SHA-256 is
`b0909520e9be11ed6d74949535840eb1df8c84ecacd5abf53d680ec7dbba8ef8`.
The source-derivation workflow retains its exact digest assertion with this
new value. Qualification work remains 180 seconds with 3 seconds of cleanup;
the original two phase workers, one archive worker, and outer limits remain.

The author module, controls, qualification runner, and test module are explicit
source-distribution inputs. The installed-resource test's explicit inventory
also now lists six Record/Slot fixture inputs already present in the parent's
`MANIFEST.in`; the unchanged parent reproduces that inventory failure and the
updated complete inventory passes.

The local development preparation explicitly records its modified parent tree;
it is not reported as a clean qualification of the parent commit. Full traced
source derivation, complete cold qualification, installed execution, and final
machine-code verification must run on the newly published exact candidate.
This component report keeps those release qualification fields false.

## Reproduction

Run from the repository root with the admitted original bootstrap directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python -B -m tools.qualify_hia_seed_scalar_liveness \
  --bootstrap /absolute/path/to/original-roots \
  --output /absolute/path/to/new-component-output \
  --corpus-root /absolute/path/to/frozen-common-source
```

The original `hia-native-source-derivation.yml` then binds the historical
seven-root carrier, executes preseed, prepares the full native authority, and
runs its existing constructor and delivery gates. No prior successful
qualification is inherited.
