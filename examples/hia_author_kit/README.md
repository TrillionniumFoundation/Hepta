# A relocatable HIA author kit

The kit has one native development build route on Linux x86-64. It takes a
reviewed standalone compiler and eight HIA sources. It invokes all three
native authors, rebuilds the original source builder and compiles 17 programs.
Neither the five generated reference files nor the Python generators are inputs
to the command. The original six-member source kit keeps its exact format and
identity. A separate source envelope uses the builder's existing multi-source
`build` operation.

## Create the kit

Use the classic executable-profile compiler with SHA-256
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.
Use fresh output directories outside the checkout. Only use outputs after
the command succeeds, since failed runs can leave partial files.

```sh
sh examples/hia_author_kit/rebuild.sh "$COMPILER" examples/hia_bootstrap "$NEW_BUILD"
KIT=$NEW_BUILD/kit
(cd "$KIT" && sha256sum --check --strict SHA256SUMS)
```

The result is a single copyable directory. The command checks the seed,
captures the inputs and verifies 25 pins before running the component builds.
The native compiler, HIA author programs and HIA packers perform every source
transformation and all assembly and framing. The shell and standard utilities
handle transport, file copies, timeouts, digest checks and comparisons.
The native children run with an empty PATH. The command has no Python fallback.

| File | Contents |
| --- | --- |
| `compiler` | Classic standalone compiler reproduced by the keyword compiler |
| `hia-source-build` | Repacked standalone source builder |
| `sourcekit.bin` | Original three builder sources and their three images |
| `sources.hiarel` | 17 named HIA assembly sources |
| `paired.hiarel` | 17 source/image pairs emitted by the builder |
| `inputs/` | Eight donor programs, author programs, fragments, pins and shell commands |
| `replay.sh` | Pinned native repacking and compilation check |
| `SHA256SUMS` | Digests of the other files for copying and comparison |

The kit includes executable code. Verify it against a trusted checkout or
independent build before use. A checksum list supplied with a copy alone does
not authenticate it.

## Work from a copy

Set `KIT` to the copied directory. These operations use only that directory
and standard Linux utilities. The first command repacks the builder and
compiles the 17 assembled sources. The second also regenerates the five
authored targets, starting from the copied inputs. It verifies the entire
result including all author inputs and both compilers.

```sh
sh "$KIT/replay.sh" "$NEW_REPLAY"
sh "$KIT/inputs/hia_author_kit/rebuild.sh" "$KIT/compiler" \
  "$KIT/inputs/hia_bootstrap" "$NEW_REGENERATION"
cmp "$KIT/SHA256SUMS" "$NEW_REGENERATION/kit/SHA256SUMS"
```

## Source and image checks

The eight donors are `source_build_policy`, `selfhost`, `source_build_packer`,
`source_build_bootstrap`, `core_json_frontend`, `scalar_leaf_native`,
`selfhost_keyword_bundle_packer` and `keyword_frame`. The kit adds the
renderer, function and keyword authors, a small record framer and the five
generated modules below.

| Module | How its source is obtained |
| --- | --- |
| `assembly_renderer` | Renderer entry plus the Core JSON frontend's shared functions |
| `selfhost_keyword_table` | Bucket layout and initializer from a 103-word vocabulary |
| `selfhost_keyword_core` | Three function overrides in the classic compiler |
| `scalar_leaf_immediates_native` | Three replacements and one appended function in the v1 leaf |
| `keyword_packer_cli` | Executable profile of the keyword bundle packer |

Two rounds of `build` and `pack` must reproduce the builder and its original
six-member source kit. The source policy, classic compiler and source packer
still have their exact existing roles. All new roles travel via the ordinary
multi-source build command. The kit independently compiles all 17 programs
with the rebuilt keyword compiler, frames the source and image pairs and
requires the entire stream to match the repacked builder's output.

`framer.hepta` accepts `H` followed by one to 256 LF-terminated names for
a bundle header or `M` followed by one LF-terminated name and a nonempty
payload for one member. Names start with a lowercase letter or digit, may
also contain dots and underscores and are at most 127 bytes. Each framer
call fits the unchanged 1 MiB input and output limits. The host concatenates
those independently framed records. The native builder checks the full
envelope and the original 64 MiB package limit.

## Independent cold-bound observation

From the checkout that produced the original cold report, with its nested
report and B3 still present, run the optional observer.

```sh
python -I -B examples/hia_author_kit/observe.py \
  --cold "$COLD" --cold-pin "$COLD_PIN" --output "$NEW_OBSERVATION"
```

The observer checks the cold source manifest and obtains the classic seed
from B3. It copies the new kit and runs both commands from the copy with
an empty inherited PATH. It checks every member against the original sources
or the local HIA author and independently compiles all 17 programs with B3.
It also checks eight malformed framer inputs, rejection of an altered image
in the six-member kit and rejection of other roles by `pack`.

`evidence.json` records the run against Hepta
`c53a47f1727609d48b5a8464fc41dfc03d2b9bc7`. The observation checks file and
process results without a system call trace. The default command here is
a development build. The checked-in HIA authors and fragments have separate
pins. The repository's existing cold admission, original Python source
regeneration checks, sealed-descriptor qualification, atomic release
publication and production defaults remain unchanged. This example supplies
no release manifest and does not replace those gates.
