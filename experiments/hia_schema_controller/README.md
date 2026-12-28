# Three complete controller schema filters

This finite qualification uses the original evidence at Hepta commit `f94386a753e5812a18f73afab68d749010ac271d`. It covers the three schema roles omitted by the seven-filter stdio qualification. A fresh receiver requires the original physical evidence directories and compiler checkout. The report contains their digests, with local paths and command arguments omitted.

## Run

Use x86-64 Linux with the original Python toolchain and dependencies, GNU ld, executable private storage and Linux memfd sealing. The recorded run used Python 3.14.4. Keep scripts and the new output outside the admitted checkout and evidence directories. The original drivers bind the physical owner files, command paths and source inventories.

- `ROOT` is the clean, fixed source checkout.
- `CHAIN` contains the original `modular`, `generations`, `word64` and `slot` evidence.
- `INPUT`, `RESPONSE` and `VERIFY` are the three complete consumer directories. Their bridge siblings have the same names plus `-bridge`.
- `OUTPUT` must be a fresh directory. Run the parent entry point from the directory containing the scripts.

```bash
python3 -I -B -u qualify.py --compiler-root "$ROOT" --chain "$CHAIN" \
  --input "$INPUT" --response "$RESPONSE" --verify "$VERIFY" --output "$OUTPUT"
```

`run_cases.py` is the bounded adapter and stdio test child. Only the parent produces a qualification report. It first re-admits the baseline, all 160 G0–G3 predecessor calls and both complete origins through `CurrentG3` and `admit_bridge`. Each role must reconcile ten compilation calls and the 25 original guarded slot-bridge controls. Original sources, identities and captures are rechecked before publication. Different receipts need independent admission with their own pins.

## Evidence and interpretation

The original selfhost driver builds the seed and two byte-identical generations. The second generation compiles the original `controller_stdio_packer.hepta`. It constructs all three executable files in mode 6 from the re-admitted classic images. A separate byte comparison and ELF inspection verify the result. For every role a short output, bad mode, incorrect magic and empty payload must be rejected without writing.

The existing `hia-asm.v2` scripted service loop produces real typed requests and responses for all twelve tools. It evaluates a 256-input transformation, adopts it, refuses stale adoption, rolls back and checks the restored slot. Each positive example and each missing-field or extra-field negative control is checked by Draft 2020-12, the original `NativeAgentSchema` adapter and a fresh controller process. The proof filter also validates the three actual retained verification receipts with role 255. Duplicate claims and missing checks are refused.

Catalog and role mismatches must return 4294967293. Malformed JSON must return 4294967295. Short, oversized, unsealed and extra-argument frames must exit 2 with no output. Each normal stdio result is one zero-extended eight-byte status. The child retains the original 20-second wall, 10-second CPU, 3-second cleanup, 256 MiB address-space and 8 MiB stack limits. Each controller process has a 3-second timeout.

| Filter | Checked requests or responses | Controller processes | Native adapter calls |
| --- | ---: | ---: | ---: |
| Input | 42 | 133 | 129 |
| Response | 39 | 124 | 120 |
| Proof | 3 | 25 | 21 |

Of the 282 controller invocations, 87 succeed and 174 reject schema violations. Six reject incorrect catalog hashes or roles and three reject malformed JSON. The remaining 12 fail at the transport boundary, including three deliberately unsealed pipes. The 25 original independent source and transport tests run separately.

After qualification, check the retained private files without launching any test binaries.

```bash
python3 -I -B audit.py "$OUTPUT"
```

This checks the two qualification scripts, classic and executable digests, the 15 packer receipts and output extents, all 282 request and response digests, exact refusal codes, case counts and the final report digest. It checks local consistency only. A fresh qualification requires the full predecessor evidence.

The output directory contains private service state, child streams, fixture records and raw frame ledgers. Only `report.json` is intended for sharing. Passing this experiment establishes the measured schema behavior. Full controller installation and a Rust MCP lifecycle have separate gates.
