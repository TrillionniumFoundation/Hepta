# ARM64 development shell and package checks

A second [physical USB run](selection-usb.json) used the verified ARM64
assembler obtained from the earlier [three generations](usb.json). The
device compiled a candidate with the uppercase scanner correction, then
used the candidate to compile its source three more times. The four
images are 327,680 bytes each, SHA-256
`95150d2e0c89955adbaae24d353cf7b4ba59f8d48af6ebc669573776aa58d75d`.
The earlier image remains available as the stable version.
The [QEMU trial](selection-qemu.json) produced the same 17 events.
The recovered outputs were compared with the QEMU outputs byte for byte.

[The shell script](slots.sh) receives all source and data before starting.
The host sends no new file or choice during the trial. Each selection starts
a fresh tool process. The local choice file is replaced by rename and the
image digest must match the selected version before execution. The script
covers 16 launches and an additional update refusal.

| Check | Observation |
| --- | --- |
| Stable A | Compiles the original toggle application. Both original uppercase module inputs exit 2. |
| Wrong update | Offering A in place of B exits 67. No new version is published. |
| Candidate B | Both modules produce ELF files identical to the independent reference. Toggle remains identical. |
| Damaged selector | Status 65, no program bytes. |
| Correct B selector with A image | Status 66, no program bytes. |
| Prepared A rollback | The next process still uses B. |
| Committed A rollback | The next process recovers the stable application result and earlier two refusals. |

The device directory and all known files were removed after rechecking the
USB binding. This covers a private directory managed by the development
shell, across fresh process launches. No app installation, signing, phone
reboot, network disconnection, power failure or persistent deployment was
tested. Digest checks assume trusted inputs and a trusted operator. They do
not authenticate a publisher.

## Repeat locally

Run from the repository root. STABLE points to stage3 from the original
qualification. MIXED points to the output of the mixed-case source replay.
Provide a fresh external directory and a trusted qemu-aarch64 executable.

~~~sh
A=experiments/hia_a64_assembler
python3 -IB "$A/usb_slots.py" --root . --stable "$STABLE" \
    --mixed "$MIXED/mixed.hepta" --out "$NEW_DIRECTORY" --qemu "$QEMU"
~~~

Only the previously bound operator can repeat the device branch by replacing
the QEMU argument with the original private `--manifest` and `--prior`
arguments used for [the earlier USB test](usb_replay.py). The controlled
device branch checks the previous device, build, boot, transport, tool
digests and original summary. It requires an existing adb server.

## Archive and Apple boundaries

[Archive replay](archive-observation.json) separately checked the two
exact unsigned Linux and Android-to-x86-64 development archives. It
verified both manifests, ran the Linux demo and matched all 832 bytes of
the sum object from the two assemblers. GCC linked a probe on Linux that
passed all 65,536 byte pairs. Run the following with the original archives
in the supplied directory.

~~~sh
python3 -IB "$A/replay_archives.py" "$ARCHIVE_DIRECTORY" "$QEMU"
~~~

[The Apple readiness check](apple-readiness.json) found both iOS SDKs,
zero registered iOS simulator runtimes, and no confirmed device or usable
signing identity. During the metadata query an Apple tool automatically
attempted package setup, which failed for lack of authorization. No
authorization or retry was attempted. Existing SDK link evidence remains
the Apple boundary.
