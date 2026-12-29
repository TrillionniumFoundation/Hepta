# A native HIA source author and keyword compiler replay

This example reconstructs the keyword semantic compiler, the v2 immediate
leaf producer and the executable keyword packer from **other HIA sources**.
The original Python AST generators and the three checked target sources are
absent from the rebuild inputs. The two function fragments contain the exact
changed functions extracted once from those checked sources. Future changes
to those functions must be authored in HIA and reviewed with the new pins.

## Standalone route

Use the reviewed executable-profile Linux x86-64 compiler with SHA-256
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.

```sh
sh examples/hia_function_author/rebuild.sh "$COMPILER" \
  examples/hia_bootstrap "$NEW_DIRECTORY"
```

Choose a fresh directory outside the checkout. Only consume results after
success. A failed run can leave partial files. The six required bootstrap
inputs are `selfhost.hepta`, `scalar_leaf_native.hepta`,
`selfhost_keyword_table.hepta`, `selfhost_keyword_bundle_packer.hepta`,
`source_build_bootstrap.hepta` and `keyword_frame.hepta`. The script checks
captured files against `input.sha256` before compilation. The shell and
standard utilities supply file transport, command tags, timeouts, digests
and comparisons. All source composition, compilation, binary length fields,
delivery framing and executable packing run in HIA processes.

| Assembly output | Base | Replaced functions | Added | Kept |
| --- | --- | --- | --- | ---: |
| `selfhost_keyword_core` | `selfhost` | f0, f30, f33 | none | 123 |
| `scalar_leaf_immediates_native` | `scalar_leaf_native` | f3, f4, f7 | f21 | 18 |
| `keyword_packer_cli` | `selfhost_keyword_bundle_packer` | none | none | 10 |

The first round compiles the HIA author with the supplied classic compiler.
The author reconstructs the three sources and derives executable headers
for the classic compiler and the immediate leaf producer. For the keyword
compiler, the record adapter frames the initializer. The keyword framer
combines that record and the rebuilt semantic image. The rebuilt packer
emits a 693,556-byte executable. The second round uses **that new keyword
compiler** to recompile the author and repeat the entire operation. The
script compares all 17 products across rounds. Each round also reproduces
the original classic compiler byte for byte.

## Source format and limits

`assemble.hepta` consumes a single input up to the existing 1 MiB executable
limit. The input concatenates a new assembly header and zero or more complete
numbered function definitions, followed by the complete original module.
Both modules must use the same v8 or v9 schema. The input grants no generic
linking or code execution authority.

The author scans function terminators, reads canonical numeric `f0` through
`f127` identifiers and merges ordered overrides with the contiguous base.
It can append one function at the next index. A header alone changes the
delivery profile. Packed words in the scanner encode the HIA assembly header,
`fn f` and the newline-delimited `end` marker in little-endian order.
The merge checks structure. The compiler independently admits the resulting
program, including the intentional scanner/keyword call signature change.

## Independent observation

Use a matching completed cold report with its original B3 and nested report.
The observer requires GNU ld and the repository's pinned Z3 Python package.
Run it from the clean checkout that generated the cold report.

```sh
python -I -B examples/hia_function_author/observe.py \
  --cold "$COLD" --cold-pin "$COLD_PIN" --output "$NEW_DIRECTORY"
```

The observer admits the existing cold identity, obtains the standalone seed
from B3 and starts the two-round rebuild. It independently compares the
three generated sources and their compiler outputs with their checked-in
references compiled directly by B3. Eight malformed composition inputs
must exit 2 with empty output.

The observer also passes a register and immediate plan from
`examples/hia_optimized_leaf` to the two rebuilt v2 producers. They must
emit identical object bytes and reject a v1 header. GNU ld links this
test object separately. The existing independent supplied-byte checker
must discharge its four violation queries after the satisfiable baseline
before the observer calls the verified `adjust` export on all 256 u8 values.

`evidence.json` records Hepta `c53a47f1727609d48b5a8464fc41dfc03d2b9bc7`.
These local example inputs are pinned separately from the cold source
contract. The trusted seed, shared sources, initial table author, transport
and verifier remain dependencies. This example neither changes the default
compiler nor establishes correctness for arbitrary HIA programs.
