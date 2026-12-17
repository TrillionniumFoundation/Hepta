# Explicit supplied-ELF word-memory proof profile

Safe Core profile version 3 checks a limited primitive Core v9 program against
the independently decoded bytes of its supplied x86-64 ELF object and final
ELF image. Its identifier is
`hia.safe-core.unsigned-acyclic-single-borrow-word64.supplied-elf.x86_64.v3`.
The default remains version 1. Versions 1 and 2 keep their original schema and
instruction admission; version 3 must be selected explicitly and requires
primitive `hepta.hia.program.v9`.

The added operations are `buffer.load.u64.le`, `buffer.load.u64.be`,
`buffer.store.u64.le` and `buffer.store.u64.be`, on the single admitted borrowed
range. Version 3 retains the existing limits: one function, at most 16 acyclic
blocks, 64 operations, six SysV ABI argument words and one borrowed range.
It inherits the unsigned types and checked casts of version 2. Calls, loops,
multiple borrowed ranges and owned allocations remain outside this profile.

## Exact proof boundary

The independent source model first checks `offset <= length` and
`length - offset >= 8`; it never establishes bounds using a wrapping
`offset + 8`. Each store replaces all eight bytes in the correct byte order.
Each load concatenates the corresponding bytes. Unaligned accesses and
partially overlapping accesses use the same byte-array semantics.

The machine model admits the reviewed 64-bit MOV access and exact register
BSWAP encodings. BSWAP requires a 64-bit REX prefix, supports all 16 general
registers, and preserves flags. A caller-memory access must fit entirely
within its admitted nonwrapping interval and respect read/write permission.
Stack and caller-memory separation retain the existing caller assumptions.

The original five obligations are unchanged: satisfiability of the caller
contract, complete machine memory bounds, SysV stack and callee-save
preservation, coverage of terminal outcomes for all inputs, and Core-to-final-image
return/abort and caller-byte equivalence. The checker binds actual object/image bytes and does not re-emit
the producer to decide their correctness. A refutation carries the failed
obligation and counterexample and has no successful claims.

The caller must still provide live initialized allocations, valid ABI inputs
and exclusive mutable access for the synchronous call. This profile does not
prove caller allocation lifetime or initialization, all HIA programs,
concurrent memory behavior, side channels, or correctness of the hardware and
OS. It also does not validate the distinct selfhost word-memory emitter.
Reports state those remaining boundaries explicitly. Validation does not
authorize execution or deploy the result.

## Explicit use

```sh
python3 -B tools/check_hia_safe_core.py \
  --source source.hepta --object candidate.o --image candidate.so \
  --foreign-extent 32 --profile-version 3 \
  --output /tmp/hia-word-proof-new
```

The output must be a new evidence directory. A successful public CLI report
has status `smt_validated_not_executed`. The paired build command accepts the
same explicit profile version; it emits and links bytes for verification.
Neither command changes Agent capability selection or existing defaults.

## Regression and adversarial controls

`tests.test_hia_safe_core_word_memory` checks supplied ELF data without
loading or executing the generated functions. It covers four standalone
LE/BE load/store cases and all four mixed-order store/load combinations with
independent symbolic offsets. Negative controls mutate both the object and
final image consistently: wrong endianness, first/last-byte-only stores,
missing upper bounds, one-byte range guards, premature abort, writes through
a read-only range and conflated read/write offsets. They must be rejected by
semantic obligations rather than only by object/image mismatch. Decoder and
SMT controls check BSWAP register selection and unchanged condition flags.

```sh
python3 -B tools/run_hia_unittest_gate.py tests.test_hia_safe_core_word_memory
```

The formal workflow retains the exact supplied objects, images, SMT queries,
reports and counterexamples as a separate artifact directory, alongside the
unchanged original proof and loaded-byte gates.
