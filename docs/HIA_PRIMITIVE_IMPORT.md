# Explicit HIA primitive import

Use this pair of Linux x86-64 command-line filters when an older checked
primitive module has to enter the scalar ELF pipeline. The normal Agent
stdio interface and its output-profile selection stay unchanged. The filters
read stdin and write stdout. Do not execute arbitrary input or output.

## Rebuild from a source-only qualification

From a clean checkout, with the standard HIA seed dependencies available
and `work` set to a fresh absolute directory outside the checkout, run

```bash
set -euo pipefail
umask 077
python3 -IB tools/replay_hia_selfhost_cold.py --output "$work/cold.json"
python3 -IB tools/build_hia_primitive_import.py \
  --compiler "$work/cold.cold/qualification.evidence/B3.image.bin" \
  --cold-report "$work/cold.json" --output "$work/readers"
"$work/readers/hia-import-primitive-elf" < examples/hia_program/counter.hepta > "$work/counter.o"
"$work/readers/hia-assembly-to-json" < examples/hia_bootstrap/components.hepta |
  "$work/readers/hia-import-primitive-elf" > "$work/components.o"
readelf -Ws "$work/counter.o" "$work/components.o"
python3 -B -m unittest tests.test_hia_primitive_import
```

The build binds the full source inventory, the cold report and all three
compiler generations. The native HIA packers write both ELF executables.
Python is used for authoring, seed construction, orchestration and tests.
After the build, each filter has a syscall adapter and embedded native
HIA code. Neither calls a host compiler, interpreter or linker.

## Contract

* The parser accepts the existing bounded assembly v1/v2 syntax for Core
  revisions 6–9. Its JSON is an intermediate representation. Check both
  pipeline exit codes and only consume an object after both succeeded.
* The second filter accepts primitive JSON v1 and v3–v9. The historical v2
  spelling is ambiguous. Nominal types, reserved selfhost module names,
  absent public scalar entry points and empty export lists are refused.
* The importer checks the original opcode revision, chain declarations and
  returned-loan restrictions. It renders pre-v8 modules using v8 syntax
  before native whole-module checking. V8 and v9 retain their revision.
  Every explicit export list is preserved in its original order. With no
  list, the existing implicit API consists of all functions with exclusively
  scalar parameters and results. Names are emitted in ASCII order.
* Input limits are 1 MiB of assembly, 8 MiB of JSON and 1 MiB of rendered
  compiler input. All downstream selfhost ABI, result, instruction, resource
  and code-size limits continue to apply. A supported revision does not
  imply that every valid module at that revision fits.
* A successful second filter returns a relocatable x86-64 scalar ELF. It may
  still have imports such as allocation routines. Check the artifact,
  dependencies and loader separately before deployment. Errors use a
  nonzero status. An I/O failure can leave a partial destination.
* The checks establish the tested compatibility surface. They do not prove
  general source equivalence, provide an installation, or activate the MCP
  service.
