# Relocations in the Android ARM64 delivery path

The physical Android API 36 run built an ELF64 ET_REL caller on the
phone. It linked that caller with each of eleven separately produced
scalar objects. The phone processed **99 R_AARCH64_CALL26 records** and
ran the linked programs on all **868 original input rows** under both
the audit and ordinary CLI. All returned bytes and exit codes matched
the earlier [scalar path](../hia_a64_link_delivery/README.md) in the
same session and the Linux x86-64 integer reference.

## Object production and checking

* The [HIA writer](rela_author.py) takes the original device-built
  caller, decodes its eight internal BL instructions, emits their
  placeholder words and RELA entries and adds one external call from a
  fixed register bridge to `__hia_scalar`. The ELF layout, symbol
  table and bridge are fixed for this caller. The resulting 5,712 bytes
  exactly match [the direct ELF writer](../../hepta/hia_machine_aarch64_elf.py).
* The phone's [HIA linker](rela_author.py) uses the original functions
  for symbol lookup, resolution and relocation application from
  [the static linker](../hia_a64_static/static.py). The driver binds
  the single external name to the selected scalar function. The scalar
  objects remain relocation-free. This test covers the caller's exact
  catalog, symbol layout and zero-addend CALL26 records.
* Seven deliberately malformed caller objects reached the HIA linker.
  Changed relocation type, symbol index, duplicate site, misalignment,
  opcode, external addend and external name all yielded empty stdout
  and exit 75 on Android and 2 on Linux. The test includes these seven
  exact fixtures in its input digest list so the relocation code can
  examine them.
* The [independent comparison](rela_linux.py) reads the actual caller
  and scalar files back as inert data. LLD resolves the external name
  with `--defsym` and produces a flat text segment per pair. All eleven
  segments matched, byte for byte, through the last scalar instruction.
  The Android executable has additional zero padding. Native Linux
  HIA reproduced the complete 65,536-byte images including padding.

The [record](result/phone/results.json) covers a fresh three-generation
source boot, four original encoder tools, eleven objects, the previous
non-relocated runs and the relocated runs. The two streams reconstructed
to 2,948,143 and 78,243,500 bytes. The [trace](result/phone/trace.json)
counted one Python process, 60 Git reads and 74 ADB calls. No ELF, raw
function body or object file went to the phone. The trial rechecked
the device binding and removed its private tree. The host retained 60
read-only products for [comparison](result/linux/linux.json). Only
source and JSON receipts are published here. This test makes no
general ELF, system installation or iOS claim.

## Reproduction

The offline checks include 228 mutations.

```sh
python3 -ISB check_rela.py
python3 -ISB test_rela.py
```

Prepare the [preceding isolated export](../hia_a64_link_delivery/README.md#reproduction)
including its pinned sources, `hepta/hia_machine_aarch64_elf.py` and
`experiments/hia_a64_static/static.py`. The Linux x86-64 replay uses
`ld.lld` with the AArch64 ELF target on PATH. Exact replay checks the
linker digest in the Linux receipt. It needs no phone.

```bash
set -euo pipefail
umask 077
cp -R "$PROJECT/experiments/hia_a64_relocation_delivery" "$S/experiments/"
cd "$S/experiments/hia_a64_relocation_delivery"
python3 -IB replay_rela.py "$ROOT" "$M3"
```

For a new physical run use the reviewed seed, authorized current boot
manifest and fresh output directories inherited from the preceding
experiment.

```bash
python3 -IB trace_rela.py --root "$ROOT" --manifest "$MANIFEST" --output "$OUT/rela-phone"
python3 -IB rela_linux.py --root "$ROOT" --compiler "$M3" --phone "$OUT/seed" --device "$OUT/rela-phone" --out "$OUT/rela-linux"
```
