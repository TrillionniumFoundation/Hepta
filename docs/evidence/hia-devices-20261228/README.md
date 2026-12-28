# ARM64 device and linked-image replay, 2026-12-28

## Scope

The Android inputs use the historical Git checkout
`c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`. The first replay and
the Apple tests used the experiment sources from
`9874cb6a039f133e9d097cf693174d933ec14c7b`. The phone-side
bootstrap uses `e3566b1c1eac3240dea3b3452502bf4fb174b91f`.
The [replay driver](../../../experiments/hia_a64_cold/replay.sh)
exports only the four inputs from the partition experiment so its
`qualify.py` cannot shadow the ARM64 qualifier. The export also includes
the frozen selfhost support contract that the resident schedule reads
during compiler mutation. The newer contract belongs to a different
experiment.

## Physical Android arm64-v8a, API 36

The Linux-seeded trial executed 94 images in 144 Android processes.
Of 968 calls, 934 returned and 34 took expected guard exits. The first
ELF, three native successors and the restored original were identical.
The 327,680-byte executable has SHA-256
`4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f`.
The three native generation calls took 64.231, 64.022 and 64.493 ms.
These are device intervals around the compiler, excluding transfers,
launches and Linux verification.

[The timing and stream delta](android-delta.json) reconstructs the
422,360-byte receipt exactly from the retained first trial. SHA-256
`8234db8db22e3b02bdce54d684b2982ef14190204868c1c822d4525fc53c3525`.
The verifier reproduced all 94 images and complete responses for
810 calls. It compared the remaining 96 compiler and Agent calls and 62 partition
calls using their retained output digests. Offline negative controls
included 35 receipt substitutions and 18 malformed inputs.

The [phone-seeded trial](phone.json) sent four plain-text files.
Android's system awk and shell bootstrapped the compiler. Three
native generations produced the same ELF before the second transfer.
The phone reused its own third generation for 212 suite processes and
689 calls, with 655 returns and 34 expected guard exits. Neither upload
carried an ELF. The seed and child digest controls returned 91 and 92
respectively, without publishing a refused result. The driver rechecked
device identity and confirmed cleanup in both trials.

The seed command took 26.272 seconds and the workload session took
36.713 seconds. These wall times cover different operations. They exclude
Linux preparation, final verification and cleanup. The three native
generation calls took 64.776, 64.368 and 64.566 ms. The timing-independent
receipt matched the retained digest
`62cbc6b8a369e0b8dcbd655d45a302aa472cececfdf5a769a020147537cb62bc`.
The host also passed 31 evidence and stream rejection tests, four exact
output modes, 480 arithmetic and memory checks and 15 negative cases.

The 62 role sources (8,209,909 bytes) and selfhost source were compared
byte for byte between the frozen snapshot and the experiment revisions.
The role probes exercise initial selections. They never issue service
actions. The original selfhost output still targets Linux x86-64.
Both profiles use a Linux controller for independent verification and
ADB transport. No application installation or upgrade is involved.

## Apple Silicon

[The Apple check](../../../experiments/hia_ios_scan/verify_apple.py)
ran 2,298 and 14,992 guard-page calls on two groups of 2 and 16 native
macOS functions respectively. The iPhoneOS 27.3 SDK linked an unsigned
87,680-byte arm64 iOS executable. All 18 linked bodies matched the macOS
object functions. Independent changes to the first and last byte of
each body triggered 36 expected rejections. The iOS executable matches
the earlier linked hash. [The receipt](apple.json) records no iOS or
simulator execution. Signing, installation and physical iOS validation
remain open. All eight AArch64 and iOS scan tests passed on the Mac.

## Reproduction

Run from the repository root with a clean frozen checkout in `FROZEN`
and a new private output parent outside both checkouts. The offline
checks below never contact a phone.

```sh
python3 -IB docs/evidence/hia-devices-20261228/verify.py
work=$(mktemp -d)
script=experiments/hia_a64_cold/replay.sh
bash "$script" "$FROZEN" "$work/host"
bash "$script" --phone-seed "$FROZEN" "$work/phone"
```

To qualify the already-authorized Android device, supply the private
manifest described in the [cold profile](../../../experiments/hia_a64_cold/README.md)
as the last argument and use new output paths. A successful live run
prints `LIVE Android receipt matched`. Offline success alone cannot
establish a fresh physical trial.

```sh
bash "$script" "$FROZEN" "$work/host-live" "$TOOL_DEVICE_MANIFEST"
bash "$script" --phone-seed "$FROZEN" "$work/phone-live" "$TOOL_DEVICE_MANIFEST"
```

On Apple Silicon with Xcode and Python 3.14 run the following.

```sh
python3 -IB experiments/hia_ios_scan/verify_apple.py
python3 -B -m unittest tests.test_hia_scan_aarch64 tests.test_hia_scan_ios -v
```
