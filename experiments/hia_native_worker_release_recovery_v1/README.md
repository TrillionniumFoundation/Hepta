# Isolated native Worker source recovery

This development component keeps all 4,298 files of Core
`7f157455a5de6775fee9a9decb638f284bc83958` (tree
`cafb54fb527cba1f9ede8460cfb034bbce9e6c0f`) unchanged.
Selected original native files are restored under `historical/`; no current
Core file is overwritten.

## Component entry

```sh
python -B -m unittest experiments.hia_native_worker_release_recovery_v1.test_source_admission -v
python -I -B experiments/hia_native_worker_release_recovery_v1/qualify_collection.py \
  --compiler /absolute/path/to/Core7f-B3.flat --output /absolute/new/evidence
```

The compiler must have 628,108 bytes and SHA256
`b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`.
Its original source has 468,872 bytes and SHA256
`30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35`.
These byte checks do not replace a fresh complete cold qualification.

The author checks every original Core file, its own sources, the manifest
and all component inputs before and after execution. It uses the current
`compile_stage` native buffer ABI and its unchanged 20-second limit.
The historical author's standalone `compile` interface used 120 seconds;
this different development invocation is stated explicitly.

Thirteen real HIA programs are compiled. Four original HIA packers construct
complete ELF files, compared against all captured adapter bytes and actual
image bodies. The unchanged seven core and ten transport tests must all run
and pass without skips. Original limits and negative controls remain intact.
GNU `as`, `objcopy`, `nm`, `objdump` and `/usr/bin/strace` are existing
development prerequisites; the product components do not invoke them.

## Full Worker boundary

The full historical authority has 1,888 paths: 208 are identical in Core7f,
1,533 are absent and 147 have changed current bytes. This candidate retains
every authority row and the original authority file. Its 22 historical files
recover 14 missing authority members, retain two identical members and use
two conflicts only inside this isolated component.

| Input | Historical component | Current file preserved |
| --- | --- | --- |
| `release_install_policy.hepta` | v8 buffer ABI; 384 members, 256 MiB volume | v8 buffer ABI; 256 members, 64 MiB |
| `sha256_stream.hepta` | v9 with a word64 buffer read | v8 with byte reads |

No conflict is resolved merely by changing a header. The full-source gate
still reports 1,519 absent paths and all 147 conflicts, and refuses subject
publication. Historical prepared subjects, installation paths and ledgers
are never selected as fresh releases.

Every component report retains `whole_release_qualified=false`,
`full_worker_release_qualified=false`, `cold_qualified=false`,
`production_activated=false` and `subject_publication_authorized=false`.
A finite component PASS does not qualify the complete installation owner,
business Worker, Runtime custody, recovery or ledger binding.

Historical provenance is commit
`ce8a38df1f242d2edd655f60a881c7651f010faf`, tree
`8260f8491b69845f07695124c5d9a9b818b0efc0`.
`SOURCE_PINS.json` binds every original Core blob and the selected historical
blobs and modes. Source controls also compare the preserved `PARTS`, `SPECS`,
native packer ABI and complete ELF template AST with the original authors.
