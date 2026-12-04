# Native HIA VerifiedProgram state and pickle protocols

This component moves the dataclass-generated `__getstate__` and `__setstate__` control flow into the compiled HIA record program. It extends the existing record object component on commit `e0b9ad1ee295d3230f56be0a6f8ec7a90eec82af`. It does not claim that the complete public verification API or its default import path has been retired.

## Ownership and compatibility

`tools/hia_verified_record_state_source.py` emits the HIA state machine used by `tools/generate_hia_verified_record.py`. HIA controls field traversal, field filtering, attribute reads, state iteration, partial writes, and the exception continuations. The C carrier retains arbitrary Python objects and performs the selected CPython primitive operations.

The new state wire uses `HIAVSQ01`, with modes 0 for getstate, 1 for setstate, and 2 for literal queries. Its workspace, effect, and literal headers are `HIAVSW01`, `HIAVSE01`, and `HIAVSL01`. The carrier exposes these operations as internal method modes 8 and 9. State effects occupy opcodes 64 through 80. The original record wire and its rejection of mode 8 are unchanged.

The normal path implements `dataclasses.fields` natively, including `_FIELD` identity filtering and ordered metadata traversal. Replacing the actual dataclasses `fields` callable is observed and calls the replacement. Missing metadata preserves the original AttributeError context under the TypeError raised from None. StopIteration during generator-style field filtering is translated to the corresponding RuntimeError with its cause and context retained. State writes use the actual zip operation so short iterators, unconsumed surplus values, partial mutations, and exceptions follow the original execution order.

## Executed qualification

| Gate | Actual result |
| --- | --- |
| State, copy, and pickle comparison | 199 original/native pairs, zero calls to the original bodies |
| State HIA ABI | 1,763 calls; 24 paths; 436 fault-position controls; 43 refusals; 10 literal queries |
| Unchanged original object gate | 1,268 original/native pairs, zero calls to the original bodies |
| Unchanged original HIA ABI | 512 calls; 28 paths; 39 refusals; 14 literal queries |
| Unchanged private construction gate | 10 isolated processes |

The gates passed on local CPython 3.12.14 and actual ROG CPython 3.14.4. The final target qualification ran all gates against one final build. It verified that all six input files were unchanged and that the emitted HIA image was byte-identical to the local final image. The target process ended with exit code 0, complete durable output, and no stderr.

The differential domain includes pickle protocols 0 through 5, copy/deepcopy, shared and cyclic values, subclasses, arbitrary field values, reordered and added metadata, pseudo-fields, 257 and 4,096 fields, replacement fields callables, iterator errors, short and surplus state, partially initialized objects, partial mutations, setter failure, and descriptor binding. The native-call profiler rejects calls into the original dataclass methods or the original dataclasses.fields body and its nested code.

The original qualification scripts and assertion budgets were not modified.

## Reproduction and retained evidence

Build with the existing `tools/qualify_hia_verified_record_build.py` and the pinned compiler, then run the two new scripts and the three original gates against that build. The archive below contains the actual build report, compiler logs and segments, input hashes, five complete qualification reports, and a hash/size index.

- Compiler B3.flat: 641,344 bytes; SHA256 `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.
- Final HIA image: 111,683 bytes; SHA256 `6007cfa80cb5c4725b53f6ba30c21094dd02d3ef771f5ccfbcf227c8bd77b658`.
- ROG extension: 156,400 bytes; SHA256 `00ad5c1f8bf006c49c9c7d46b71578b672f3670ff50daf80fbdce24c5787a25c`.
- Full target archive: [rog-qualification-v1.tar.gz](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record_state/rog-qualification-v1.tar.gz), 52,121 bytes; SHA256 `ff56a8fcac426b46d79fcbd9aef30c3249d4175e7bb11934e550191389107ff8`.
- [Qualification manifest](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record_state/qualification.json) pins all six source files and the original reference.
- [Target process receipt](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record_state/target-process.json) records the authoritative terminal state and full stdout.

## Remaining boundaries

This qualifies the component's normal CPython builtins and its tested dynamic metadata/callable behavior. Arbitrary replacement of all dataclasses tuple/zip/object/getattr globals, exact function and generator reflection, all allocation-failure schedules, exact traceback shapes, and garbage-collection scheduling remain outside the completed gate. Public verification, reporting, provider selection, and default-import retirement must be qualified separately before deleting their original implementations.
