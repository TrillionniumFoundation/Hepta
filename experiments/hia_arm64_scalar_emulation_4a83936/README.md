# HIA ARM64 scalar emulation

This is an offline, fixed-corpus replay for Hepta revision `4a83936dafebe1783a4174edfaf6a7dbf1909a70`.
It checks the original `cross/SUMMARY.json`, 11 sources, 33 objects and 33 linked images against pinned SHA-256 values before creating an emulator. It imports no Hepta code and accepts no new workload, raw code, assembly listing, executable or library option. Run it in a trusted local checkout. The output directory from `tools/check_hia_arm64_scalar_cross.py` must match the original corpus byte for byte.

## Reproduce on x86-64 Linux

Use a fresh virtual environment and the pinned manylinux wheel. The only external dependency is Unicorn 2.1.4. With a local wheel cache, pip also accepts `--no-index --find-links /path/to/wheels`. From this directory run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: --no-deps --require-hashes -r requirements-x86_64-linux.txt
CROSS="$work/results"  # output from docs/HIA_ARM64_SCALAR_CROSS_CHECK.md
.venv/bin/python -I -B check_hia_arm64_emulation.py --cross "$CROSS" > replay.json
cmp emulation.json replay.json
.venv/bin/python -I -B test_refusals.py --cross "$CROSS" > replay-refusals.json
cmp refusals.json replay-refusals.json
```

## Observations and limits

The script locates the exported function in Mach-O or ELF by parsing section headers, symbols and Apple platform fields. It maps only the verified text at a synthetic address in an ARM64 Unicorn VM. The VM has an RX code page and an RW stack page. Every run is capped at the exact function length, from 14 to 99 instructions. The script checks the instruction and stack traces, initialization before stack loads, the full unsigned result in x0, preserved x19 through x29 and d8 through d15, unchanged platform register x18 and restoration of SP. It also checks that these particular leaf functions preserve LR and return to it.

The 11 programs provide 868 input rows. Each row runs for the iOS, macOS and Android object and linked image. This gives 5,208 baseline calls with zero-extended arguments. A further 5,208 calls vary sentinels, stack fill and condition flags. Of those, 4,878 also fill bits above narrow arguments with ones. This extra pass tests robustness, including inputs outside Apple's usual caller extension convention. The two passes do not expand the logical source case count. The full corpus contains 11 unique code bodies. Each x0 stream digest hashes consecutive eight-byte little-endian returns in workload order, baseline first.

Only u8 inputs are exhaustive. The 32-bit and 64-bit functions use samples. This does not exercise a native CPU, OS loader, signed app, SDK integration, device networking, general AAPCS64 conformance or a performance benchmark. The result applies only to the pinned scalar functions. Refusal checks run in an isolated temporary copy and leave the source fixtures untouched.
