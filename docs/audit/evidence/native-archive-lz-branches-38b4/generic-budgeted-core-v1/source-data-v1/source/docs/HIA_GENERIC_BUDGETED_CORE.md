# Explicit whole-program budgeted Core requests

`hepta.hia.generic-budgeted-complete-modules.v1` admits one complete HIA source
or primitive v9 linked Core together with an explicit complete partition.
Every public request call rechecks all original source bytes, full Core type,
effect, SSA, call, CFG and resource rules, then reuses the existing budgeted
Core body checker. A supplied projection is data and is regenerated in full.

The interface supports the retained five scalar types (`u64`, `usize`, `u32`,
`u8`, `bool`) and two borrowed resource types (`readbuf`, `mutbuf`) in their
existing restricted opcode and effect domain. The selected public root keeps
the three-buffer `readbuf, mutbuf, mutbuf -> u32` ABI. Source functions and
modules must not be mutually recursive; the already explicit narrow `f45`
self site retains its original debit rule. This version rejects existing scalar
public exports rather than silently replacing their public interface.

Every module keeps the original 128 definitions-plus-imports, 1,536 blocks and
8,192 ordinary-operation limits. A function keeps 256 blocks and 2,048 allocated
values. The whole source may exceed 8,192 operations when its complete partition
meets each unchanged module limit. HIA text and complete Core retain their
existing independent input and structural bounds; splitting is not a waiver.

The normal author `python -m tools.generate_hia_generic_budgeted_capacity_witness`
creates `examples/hia_capacity/generic_budgeted_8262.{hepta,core.json,partition.json}`.
Its `--check` mode verifies all three complete generated files without rewriting
them. The witness contains 65 functions and 8,262 ordinary operations, with
4,166 and 4,096 operations in its two modules. `f0` reads an eight-byte seed,
calls all 64 helpers in sequence, writes the complete eight-byte result, and
returns 8. Each helper adds its index 127 times with wrapping u64 addition.
Thus the output is `(seed + 264160) mod 2^64`, encoded little-endian.

`python -m tools.prepare_hia_generic_budgeted_core_requests` requires `--input`,
`--input-kind`, `--partition`, `--public-entry` and `--output`. It writes complete
Core, the source-bound projection, and module requests as data. Its `--check`
mode rederives these bytes and checks the existing output directory.

This new source/data entry does not select a native authority, alter an existing
127/128 compiler profile, create normal component production, or grant cold or
release qualification. Native frontend/object/linker behavior and the final
ordinary entry behavior require their own actual, source-bound observations.
Input borrows still require the caller's complete ABI and physical storage
obligations; symbolic resource origins alone do not prove physical separation.
