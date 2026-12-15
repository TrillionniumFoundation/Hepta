# Rebuilding the v9 development compiler from R2

On Linux x86-64, use this checkout and the original v9 compiler source from
[Hepta 09b54a9](https://github.com/TrillionniumFoundation/Hepta/blob/09b54a915d22d268cb8912600b91783923da9c87/examples/hia_bootstrap/selfhost.hepta).
Set HEPTA09 to the latter checkout. Run from the root of this R2 branch.

```sh
set -eu
work=$(mktemp -d)
python3 -B -m tools.hia_r2_v9_bridge \
  --v9-source "$HEPTA09/examples/hia_bootstrap/selfhost.hepta" \
  --output "$work/build"
"$work/build/hia-v9" < tools/hia_bridge_data/hello.hia > "$work/hello"
chmod 700 "$work/hello"
"$work/hello" </dev/null
```

The example prints `HIA`. The optional `--r2-b3 PATH` argument starts with
the checked R2 flat image instead of rebuilding the seed. With no image,
the host seed and linker build B0, then B1 through B3 reproduce R2. Python
orchestrates the checks. The generated compiler executables read assembly on
stdin and write bytes to stdout. No Python process is needed to invoke them.

The bridge expands the single v9 little-endian word load into ordered byte
loads so R2 can build a compiler that understands the original v9 source.
The run verifies the exact executable hashes, recompiles the compilers,
compares the flat images and returns from widened v9 to the initial R2 bytes.
The original v9 must reject the larger R2 source. The widened variant admits
up to 8,576 operations, with a distinct identity. Keep it separate from
the original 8,192-operation compiler.

Use `v9.bin` as the development input to the pinned Runtime Worker
reproduction. Use `hia-v9` for standalone assembly. The flat and ELF formats
are different. A successful run writes `chain.json` last. It demonstrates
this bootstrap and sample on one target and grants no production admission.
