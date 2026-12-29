# Native HIA profile author

Three existing HIA source files and the [author kit](../hia_author_kit/README.md)
suffice to rebuild eight more checked-in HIA modules. This example runs on
Linux x86-64. Its default command uses the kit's classic compiler, original
six-member source kit and source builder. The eight reference targets and
Python generators are absent from its build inputs.

```sh
sh examples/hia_profile_author/rebuild.sh "$KIT" examples/hia_bootstrap "$NEW_DIRECTORY"
```

Use a trusted kit and a fresh external directory. Only consume outputs on
success. The script verifies the captured sources, scripts' data and compiler
images before executing the native tools. It requires the kit's original
`pack` operation to reproduce the complete source builder. The built-in
`build` operation then compiles all eight generated sources in a single
envelope. Its 16-member output must match every source and flat image from
the independent standalone compiler path. Both paths use the reviewed HIA
compiler implementation. Neither path grants release authority.

## Derivations

| Tag | Target | Donor |
| --- | --- | --- |
| F2 | `borrowed_write_module_frontend` | `borrowed_module_frontend` |
| F3 | `borrowed_cfg_module_frontend` | `borrowed_module_frontend` |
| L2 | `borrowed_write_module_linker` | `borrowed_module_linker` |
| L3 | `borrowed_cfg_module_linker` | `borrowed_module_linker` |
| P1 | `core_admission_cli_packer` | `native_filter_packer` |
| P2 | `core_workspace_json_packer` | `native_filter_packer` |
| P3 | `core_workspace_facts_packer` | `native_filter_packer` |
| P4 | `agent_snapshot_json_packer` | `native_filter_packer` |

The kit's function author applies the module header in each short include.
For L2 and L3 it also replaces function 20 with the shared descriptor writer.
That 3,751-byte function was extracted once from the v2 linker. It uses a
separate constant for the u64 result type code, which the original v1
function shared with the version number. No other function is copied into
a fragment.

`specialize.hepta` receives a two-byte tag followed by this prepared module.
It searches inside the numbered function for a complete canonical u64
constant instruction with the requested SSA register and old value. Each
replacement must occur after the preceding one. The seven-rule maximum
reserves 140 bytes for decimal expansion. The decimal formatter is shared
in source form with the keyword author. The shell binds the reviewed
tag, module, header and donor selection with `profiles.txt` and the input
pins. Both the source and resulting image must match `output.sha256`.

F2 and F3 change the JSON schema, packet magic and version. L2 and L3
update the link header, object flags, symbol namespace and ABI descriptor.
P1 through P4 compute mapping size, output capacity and workspace offset
and extent. The packer author starts with six expected little-endian words
of the existing filter and writes only the immediate fields involved. The
output capacity is a multiple of 256 for all four profiles, so the low
byte at 319 stays zero. The observer checks all four bytes at each field
including that byte.

| Tag | Wire magic | Output bytes | Workspace bytes |
| --- | --- | ---: | ---: |
| P1 | HIACV001 | 67,108,864 | 33,554,432 |
| P2 | HIAWJS01 | 16,777,216 | 75,874,440 |
| P3 | HIAWJS01 | 67,112,960 | 16,785,408 |
| P4 | HIAJSN01 | 67,112,960 | 16,777,216 |

## Independent observation

From the matching cold checkout, retain the original report, its nested
report and B3. Supply the report digest as a separate input.

```sh
python -I -B examples/hia_profile_author/observe.py \
  --kit "$KIT" --cold "$COLD" --cold-pin "$COLD_PIN" --output "$NEW_OBSERVATION"
```

The observer checks all source bytes, compiles each original with B3 and
compares all 950,236 machine bytes. It independently parses both envelopes.
Nine malformed specialization inputs must exit 2 with empty output.

For each borrowed profile, the observer sends a store and load example
through the generated frontend, the original B3-built object producer and
the generated linker. Each stage must reject the other profile's input.
The observer verifies the linked image and descriptor. It does not call the
borrowed program or assert ownership of a mutable buffer.

Each filter packs a B3-compiled HIA echo function. The observer checks the
actual immediates at offsets 190, 319, 327, 333 and 352. It executes all
four packed programs with an empty PATH and requires exact binary echoes
of 65,794 bytes and refusal of a wrong input magic by each packer.

`evidence.json` records a run against
`c53a47f1727609d48b5a8464fc41dfc03d2b9bc7`. This example retains the
original donor sources, two separate borrowed object producers for testing,
host file transport and independent cold qualification. The local author and
fragments have separate pins. The original source contract and published
toolchain remain unchanged.
