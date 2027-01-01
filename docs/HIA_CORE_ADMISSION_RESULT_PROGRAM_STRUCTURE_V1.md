# Native primitive-program structure diagnostics

The explicit `ProgramStructureResultSelection(path, expected_sha256)` consumer
accepts exact raw JSON bytes and returns the refusal chosen by the HIA producer.
It preserves the original primitive program-structure pass, including program
fields, schema features, module names, complete function declarations, duplicate
functions, and explicit scalar exports. The embedded function result preserves
its original reason, location, related values and message parameters.

This is a structure stage. `structure_accepted` does not admit instruction bodies,
composite programs, module workspaces, execution or adoption. The complete Core
input and body checks remain separate. No default Worker or native selector is
activated by installing this source resource.

## Exact boundary

The producer implements the raw `program_shape` structure policy. Both this raw
policy and ordinary Core `_decode` accept the existing integer-only JSON number
grammar. Valid general-JSON spellings such as `1.0`, `1e0`, `-0.0` and `1e999`
are refused at the scanner boundary, including inside uninterpreted instruction
`attrs`. A permanent regression checks all four spellings against the retained
raw producer, the result-producing HIA module and ordinary `_decode`, preserving
the actual `E_HIA_FORMAT` tuple. This is an inherited Core wire restriction, not
a regression introduced by the diagnostic producer. The separate full-JSON
Agent data decoder has a different input domain.

The normal host `_decode` path also has a decimal integer materialization boundary.
For example, a 4,301-digit integer in an instruction's uninterpreted `attrs` can
pass the raw structure stage while `_decode` rejects it under its 4,300-digit
host limit. A permanent test retains this difference. This component must not be
described as equivalent to the entire ordinary Core input chain.

Malformed JSON, duplicate decoded keys and scanner budgets are handled before
program structure. Program fields precede schema, module and function inventory
checks. Function shape precedes duplicate-function and export checks in the
original order. The HIA branch writes the first actual refusal; the host does not
reparse the submitted JSON or call the host semantic checker to infer diagnostics.

An invalid function name can still be an arbitrary string in the original error
location. The outer result therefore retains a native-selected UTF-8 arena span,
including empty strings, non-BMP characters, escaped spellings and long strings.
The consumer does not truncate such names or reinterpret them as admitted ASCII
identifiers. A missing or non-string name retains the original `None` location.

## Result protocol

The image manifest schema is
`hepta.hia.core-admission-result-program-structure-native.v1`.
The result protocol is `hepta.hia.core-admission-result.v1`, scope
`program-structure`, scope ID 2. Its 512-byte trailer consists of a 192-byte outer
record and the original 320-byte function-result record.

The outer record binds the same-call tag, input length, returned status, program
reason, schema-derived feature flags, function indices and selected string span.
The nested record retains the actual function or scanner refusal. The consumer
checks the outer stage and record invariants before projecting the nested result,
then checks all applicable arena/span and location invariants. A tag correlates
one invocation; it is not a semantic proof or executable authority.

The public caller supplies raw bytes and an exact selected manifest digest.
Schema features are derived by HIA, not supplied as caller flags. The source,
manifest, image and loaded mapping retain their own identity checks. Buffer
allocation and execution supervision remain host responsibilities.

## Input and compiler budgets

| Scope | Bound |
| --- | --- |
| Raw program input | 8 MiB |
| Decoded nodes | 262,144 |
| JSON depth | 64 |
| Subject functions | 1,024 |
| Blocks in each subject function | 4,096 |
| Generated diagnostic module | 55 functions, 838 blocks |
| Diagnostic operations including terminators | 4,500 |
| Largest diagnostic function | 121 blocks |
| Largest diagnostic function/block parameter lists | 8 / 15 |

The diagnostic module fits the unchanged classic compiler limits of 128
functions, 1,536 blocks, 8,192 operations including terminators, 256 blocks per
function and 16 parameters. Subject admission bounds and the compiler's own
module-size bounds describe different objects.

## Source and package selection

The source resource is
`examples/hia_bootstrap/program_admission_result.hepta`. A source checkout binds
it under its real repository root. An installed package binds it under
`hepta/_data/examples/hia_bootstrap/program_admission_result.hepta`; no current
directory or old function-image fallback supplies a missing resource. The package
resource inventory and installed-resource consumer include this explicit dynamic
source-path binding.

The four implementation files are the HIA source, its Python author, the result
consumer, and source/protocol tests. The initial frozen source/VM qualification
passed 17 tests with zero skips: 240 new and 92 retained-image VM invocations,
plus a separate public VM owner witness. All 1,767 selected base Python/retained
HIA members and all four candidate files kept their before/after identities.
Those are source/VM observations, not native execution or all-input refinement.

## Permanent native qualification

From a complete clean Linux x86-64 checkout, run:

```sh
python -B tools/qualify_hia_program_admission_result.py \
  --expected-commit FULL_COMMIT_SHA \
  --output /absolute/fresh/directory/outside/the/checkout
```

The qualifier freezes 1,131 fixtures before native compilation, builds the
original B0 seed and identical B1/B2 compiler generations, and compiles the
committed diagnostic source with that actual B2. Sixteen functional groups
exercise both direct calls and the real selected consumer. One protocol/custody
group adds 12 native entries and 106 recorded observations. A successful run
therefore requires exactly 2,274 native entries in 17 groups.

Full error tuples are retained as canonical UTF-8 JSON with ordered location
pairs. The parent independently compares every functional tuple with the frozen
reference, including complete 8 MiB boundary names. No input, expected value or
diagnostic is truncated. Protocol controls cover malformed frames, arena and
string bounds, cross-call tags, outer-before-inner validation, actual during-call
source/image/manifest drift, and loaded mappings. Each native group retains the
original 20-second wall, 10-second CPU and 3-second cleanup boundaries. These
finite groups are qualification coverage, not a proof for every possible input.

The independent native qualifier must build and execute this exact integrated
source, exercise both the actual image and `ProgramStructureResultSelection`,
check loaded bytes and RX mappings, preserve the original finite budgets, and
retain all input, output, source and cleanup observations. Native qualification
and the installed-wheel consumer remain separate gates. Neither can be inherited
from the earlier function-only component.
