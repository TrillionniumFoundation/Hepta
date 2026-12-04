# Original actual macOS native failure — preserved, not qualified

The source candidate was `cc2a72a4e8f91c1330ed2e67a2398b52f16309b5`.
Its original CI preparation run was [47341563417](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47341563417).
The exact prepared bundle manifest SHA-256 was
`a22266dec4a635cc5e5d516b72c2c01bf730e5de2c063ed47e86636449dbdaa8`.
All source, object and finite-caller bytes were retained for this attempt.

Original native job `1a24138d1b6-e37d-9c4b` ended FAILED, exit 1,
without timeout. Five discovery/build/link commands succeeded; the sixth
command directly executed the newly linked arm64 Mach-O and exited with signal
6 before any HIA result. All six children completed and reached ECHILD.
There were zero successful scenarios and zero HIA call observations.

The complete 180-byte target stderr names the missing LC_UUID. The complete
94,040-byte target executable independently has no UUID load command.
The source link option `-Wl,-no_uuid` caused this target compatibility failure.
The correction removes that option and rejects an executable unless it has
exactly one nonzero 16-byte UUID before execution. The actual failed image is
rejected by the corrected observer without executing it.

## Complete originals

`NATIVE-ORIGINAL-FAILED.zip` contains all 27 ordinary original output files,
2,583,144 bytes including the complete 2,473,712-byte report, all six command
intents/results/streams, the caller object and final native executable.
The archive is 385,003 bytes with SHA-256
`f8c803d91442896d9a96134d1d1f89eba468800b70985b418fcf105456f54b8c`.
The inventory preserves original modes, full hashes and physical timestamps as
exact JSON integer bytes; no JavaScript float serialization was used.
The read-only archive collector reread all original files and physical tuples
twice and completed successfully. Independent readback verified every member,
CRC, mode, full hash, command result and the final Mach-O load command table.

`INDEPENDENT-READBACK.json` is the resulting pure-file observation.
`read_failed_native.py` repeats that observation without native target
execution:

```sh
python -B read_failed_native.py \
  --archive NATIVE-ORIGINAL-FAILED.zip \
  --inventory NATIVE-ORIGINAL-FAILED-INVENTORY.json \
  --observer ../../../tools/qualify_hia_apple_aarch64_native.py \
  --output independent-readback.json
```

The fixed observer is 13,740 bytes with SHA-256
`9224a00e6bd80f704984fbe57e30022c1c299469685a21f805e1db2d3941d31d`.
A new prepared source candidate must obtain its own original actual native
result. This failure remains a failure. It grants no macOS pass, iOS execution,
installed MCP qualification or actual mapped-byte proof.
