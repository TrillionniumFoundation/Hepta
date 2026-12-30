# Native HIA bridge for a checked scalar subset of Core v6

The private Linux x86-64 command accepts `hia-asm.v1` or `hia-asm.v2` text
declaring primitive Core v6 and writes an ELF64 relocatable object to
stdout. [The launcher](assemble.sh) sequences HIA executables and publishes
output only after success. It needs a trusted private installation, Bash and
standard Linux utilities. Text parsing, whole-program verification, profile
checks, the single schema-byte change and object emission run in HIA.

## Reproduce

Supply a trusted G3 directory containing `compiler` and `elf` matching
[the pinned inputs](inputs.sha256). Set `ROOT` to the checkout root, `D` to
this experiment and `G3` to that directory. Use a new private output path.

~~~sh
set -eu
base=$(mktemp -d)
bash "$D/build.sh" "$ROOT" "$G3" "$base/bin"
"$base/bin/assemble.sh" < "$ROOT/benchmarks/hia_upstream_factorial/floor_reference.hepta" > "$base/floor.o"
python -IB "$D/check.py" "$ROOT" "$base/bin" > "$base/report.json"
cmp "$base/report.json" "$D/result.json"
python -IB "$D/author.py" "$ROOT" > "$base/reproduced.inc"
cmp "$base/reproduced.inc" "$D/gate.hepta.inc"
~~~

Only the last four lines use Python, for differential tests and optional
source regeneration. [The build](build.sh) selects the `selfhost_exec`
entry of the existing assembly frontend and whole-Core checker. The
[checked-in HIA prefix](gate.hepta.inc) calls the original admission entry
renamed from `f0` to `f76`. All other original function names and bodies stay
unchanged. [The generator](author.py) uses the repository's authoring
helpers. The G3 compiler builds all three commands from HIA, including the
1,528-block combined gate. Source and executable digests are checked.

## Admission and scope

1. `frontend` parses the actual text with `assembly_core_frontend.hepta`.
   The gate accepts a 33–65,536 byte JSON document with the exact leading
   schema field emitted for v6. Tool-specific workspace limits also apply.
2. `gate` runs `core_admission.hepta` on the original v6 graph, including
   SSA, type, effect, resource, export and control-flow checks. It checks
   the parsed schema again. It traverses the admitted nodes and requires
   one function, sole export `target(i32,i32) -> i32` and exactly `trap`
   permission. All block parameters and instruction results must be `i32`,
   `i64` or `bool`. Returned-loan contracts are excluded.
3. The gate admits `const`, `int.cast`, checked integer `neg/add/sub/div/rem`,
   comparisons `ge/gt/ne/lt`, `bool.and`, `bool.or` and `select`. Terminators
   are `jump`, `branch` and `ret`. Calls, memory operations and chains are
   excluded. It copies the admitted bytes and changes only byte 30 from
   ASCII `6` to `8`. Rejected requests release no object.
4. `admit` verifies the resulting v8 graph again. Only then does the
   pinned G3 `elf compile` consume it. The standard G3 assembly and JSON
   paths still reject these v6 inputs directly. No production policy changed.

## Why the version change preserves these Core computations

The added features between v6 and v8 are recursive buffer chains and
returned parameter loans. The admitted graphs contain neither. For each
graph the check compares the full decoded documents excluding only the
schema value. It also compares the two schemas' operand, result, literal,
effect, trap and semantic rules for all 14 operations, scalar type groups
and terminators. All 14 occur in the four original examples.

For any pair of input words the two executions start with identical block
bindings. At a matching instruction the operands, widths, attributes and
semantic rule coincide. Both produce the same value or trap at that
instruction, including checked casts, overflow and zero divisors. Each
terminator therefore returns the same value or chooses the same edge with
the same simultaneous parameter bindings. Induction gives equal finite
execution prefixes, including every return and trap. This argument assumes
the declared shared scalar semantics. It imposes no termination claim and
does not establish machine-code correctness.

## Evidence and limits

[The check](check.py) compares both spellings byte for byte at native Core
output and final ELF output, and compares the native object against the
existing explicit v8 entry. Separately the hosted verifier admits both
graphs and the hosted direct emitter produces identical objects across
the schema change. The hosted and native backends use different lowerings,
so their hashes are reported separately. No sample object is linked or run.

| Source | Blocks | Operations | Native ELF bytes |
| --- | ---: | ---: | ---: |
| `c_stb_div_floor-before.hepta` | 29 | 94 | 10,328 |
| `c_stb_mod_eucl-after.hepta` | 7 | 9 | 2,216 |
| `c_stb_mod_eucl-before.hepta` | 7 | 9 | 2,216 |
| `floor_reference.hepta` | 1 | 16 | 1,264 |

[The retained report](result.json) also covers an independently written
scalar example and 18 refusals. They include malformed text, an invalid
SSA reference, a missing edge target, wrong types and effects, an out-of-range
literal, other schemas, a self-call, unsupported local types, an oversized
document and valid v6 graphs outside this profile. A rejection records its
stage and launcher exit status. The seed, HIA implementations, OS and ABI
are trusted. This experiment grants no production admission and makes no
general v6 compatibility or machine safety claim.

## Native arithmetic replay

The [numeric caller](numeric.py) uses the [integrated emitter](../hia_unified_x64)
and checks the eight ELF digests before loading anything. With trusted inputs
and a private working directory, run `python3 -IB numeric.py "$ROOT" "$BIN"`
from this directory. ROOT is the pinned 13127fd checkout and BIN is the
installed unified bin directory. [Results](numeric.json) cover 133,292 x86-64
calls with no differences from the C and Python oracles. Inputs avoid
division by zero, INT_MIN divided by minus one, and legacy intermediate
overflow. Only repaired versions run the additional boundary rows.
