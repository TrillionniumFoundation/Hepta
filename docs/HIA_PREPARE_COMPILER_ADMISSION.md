# Native prepare compiler admission

This component moves the second public-prepare wire admission into HIA while preserving the existing compiler and generation state-machine bodies. The migrated decision occupies the 606-byte machine interval `[0x7f0, 0xa4e)` in the combined prepare plumbing. Its replacement is a mechanical call to the HIA admission entry.

## Source relationship

The predecessor is commit `b8ce59140aa6c2a7bbf4b6ce694a2916e15c4ec6`, which already contains the first prepare admission migration. The generator pins all four complete predecessor sources. Its inverse accepts only the exact predecessor or its exact generated successor; appended or unrelated edits are rejected. `retained_reader` composes this inverse before older admission and release readers.

All 50 retained adapter function bodies and all 24 retained packer function bodies remain byte-for-byte identical after renaming their entry functions. The standalone bridge and its combined-plumbing slice assemble to identical machine bytes. Bytes outside the 606-byte admission interval remain identical, including pointer and overlap checks, the 20 MiB workspace requirement, identity checks, lock operations, system calls, and original refusal paths.

The new private admission frame is 16 bytes: `HIAPCD01` and the mode word. The HIA entry only reads its arguments. It retains the original bind, compile, retire, exception, engine, and metadata wire conditions. In particular, compile ABI length may be zero; core length is at most 8 MiB, ABI length at most 5136, and path length is 1 through 4095. A separate metadata length check precedes its magic load.

## Fresh validation

The evidence directory records a new native execution on AI395 after the transient local environment was lost:

- Six source controls passed: complete inverse and replay, retained function bodies, read-only HIA and original compiler limits, unchanged non-admission bytes, unchanged source-file identity during regeneration, and rejection of unrecorded source edits.
- Four actual native compilations completed, two each for the adapter and packer. Each pair produced identical images.
- Twenty-one ordinary valid requests called the HIA admission entry.
- Forty-two paired predecessor/successor bridge observations used those same valid requests. The probes stop at the accepted boundary before identity, locks, and system calls. Input, output, private frames, and the entire allocated workspace remained unchanged.

| Native image | Bytes | SHA-256 |
| --- | ---: | --- |
| Adapter | 222669 | `597792e3aa3715214bbaed42ebb2be872f2d5f227151f5558e76ef25d5b11f8b` |
| Packer | 214629 | `0a5ff3f0a8d9fe419d6185fa44a7317463e6afaa0300cea72d4ad914e9308e23` |
| Retained compiler | 673413 | `bfd603dd2b40974d2083b567b4295fb3975938da8435dd636514fc197c485de0` |

The adapter has 53 functions, 660 blocks, and 2521 operations; its largest function has 65 blocks. The packer has 26 functions, 85 blocks, and 4914 operations; its largest function has 30 blocks. Both remain within the retained native compiler limits.

Run source controls with:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p test_hia_prepare_compiler_admission.py -v
```

Run fresh component native qualification with an explicit retained flat compiler and a new output directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m tools.qualify_hia_prepare_compiler_admission \
  --compiler /absolute/path/to/retained-B3.image.bin \
  --output /absolute/path/to/new-component-evidence
```

The report intentionally leaves complete generation semantics, whole native release, and installed Worker qualification false. Those require the final composed product and its actual source/product binding. This component does not change global support or release contracts.

## Recovery identity

The earlier local component commit `f8cb4de88dedd195eee0f11940ba324f4b9964db` was lost when transient storage reset before it was transferred. This is a new recovery commit; it does not claim to recover that commit object. The four regenerated native source files and both newly compiled native images exactly match the previously recorded hashes. The generator, source tests, qualifier, and evidence were reconstructed and executed again in persistent storage.

The initial source-test launch returned an indeterminate receipt. Its job directory and log were absent, and the runtime subsequently fenced the original launch using its exact request digest. The six successful source controls in this commit are from the subsequent recorded run, not from that indeterminate receipt.

Full native outputs and original compilation receipts are retained at `/var/tmp/hia-prepare-compiler-admission-873998/native-evidence` on AI395. The committed component report contains their content hashes, source identities, and observed results.
