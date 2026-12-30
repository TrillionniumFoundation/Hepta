# Android static execution of the portable SDK corpus

This experiment runs a fixed AArch64 executable built by the Android NDK with its static bionic runtime. Linux qemu-user executes the guest instructions and translates system calls to the host Linux kernel. No Android framework, Android kernel, mobile linker, app sandbox, device or network service was involved. These observations cannot establish execution on Android or iOS.

The available Apple Silicon host had the Android emulator tool and the iPhone Simulator SDK. The standard Android SDK system-image directory contained no system image, the standard Apple runtime locations showed no installed iOS image, and the private simulator runtime query failed. The Linux build host had qemu-aarch64 and no Android SDK or emulator in the checked locations. No mobile target was created or connected.

## Evidence

Two builds in separate private directories on Apple Silicon produced the same executable SHA-256. The NDK reported revision 28.1.13356709 in its metadata and r28b build 13356709 in the ELF identity note. The program targets arm64-v8a, API 24. The final Linux runs under qemu-aarch64 10.2.1 produced identical JSON.

| Check | Result |
| --- | ---: |
| HIA byte-identical object and linked functions | 49 |
| Normal returns compared to the VM | 3,098 |
| ABI descriptor rejections | 79 |
| VM traps reproduced by unhandled SIGILL | 66 |
| Same trap cases independently located in a second child | 66 |
| Unique function and UDF offset pairs | 31 |
| Trap cases with changed output before failure | 8 |
| Rejected static ELF mutations | 55 |
| Rejected instruction changes at observed trap sites | 93 |

The frozen corpus covers scalar, control flow, read-only buffer and mutable buffer profiles. Its sibling experiment `hia_portable_sdk_corpus` defines the corpus, ABI tests and full-buffer comparisons. Input lengths reach 65,535 bytes. Each returning case uses the same VM-derived C check used on native macOS. The static caller also tests size, null and overlap errors on the borrowed interfaces. A successful call to the test runner reports `passed 3177 calls`.

`elf.py` checks ELF64 AArch64 ET_EXEC, API and NDK metadata, no interpreter or dynamic dependencies, non-executable stack, presence of the GNU RELRO segment, load permissions and 16 KiB alignment. It compares all 49 linked functions byte for byte to the HIA objects and checks static direct call destinations from the C runner and its outlined helpers. It checks the entry against `_start`, the startup branch, the ADRP/LDR operands and referenced address of `main` in x2, and the BL target of `__libc_init`. It also checks direct C call sites to `write`, `mmap`, `sigaction`, `memcpy`, `memset` and `memcmp`. These are structural checks of this pinned link. They do not prove the correctness of bionic, all control flow or arbitrary NDK versions.

`traps.py` replays the 66 omitted VM cases and requires their independent direct models to agree on fault category and committed bytes. Each case uses two fresh children under QEMU. The first runs with ordinary unhandled SIGILL. The second uses the fixture's own SA_SIGINFO handler for SIGILL to report only the fault offset relative to the test function. A bounded shared file maps the inputs, writable output and guard regions in each child. Both passes compare the entire postimage with the reference, including the eight partial-write cases. No process debugger is used.

`run.py` requires an aligned offset at UDF #0 and exact preceding AArch64 checks and branch conditions. The observed checks account for 62 bounds cases, two invalid shift counts, one addition carry and one subtraction borrow. The categories describe recognized guard sequences in these specific functions. They are finite evidence, with no proof of all register values or of behavior for other inputs. All negative controls modify copies in the checker. No modified image is run.

## Replay

Use the sibling SDK corpus and its required kit, trusted fixtures and Python version. Set `KIT` and `HEPTA` as in that experiment. From the checkout root on Linux x86-64 prepare the packet and trap vectors.

```sh
D=experiments/hia_portable_runtime
S=experiments/hia_portable_sdk_corpus
M=experiments/hia_portable_mutable
python3.12 -IB "$S/prepare.py" --kit "$KIT" --hepta "$HEPTA" --mutable "$M" --out corpus
python3.12 -IB "$D/traps.py" --packet corpus/packet.b64 --hepta "$HEPTA" --mutable "$M" > traps.json
```

Use an Apple Silicon NDK host with the same two experiment directories, packet and trap file. Set `NDK` to the r28b root. The build only links the fixed corpus and refuses unexpected identities. Its Linux NDK host path is also selectable automatically, but the recorded image was built on macOS.

```sh
D=experiments/hia_portable_runtime
python3 -IB "$D/build.py" --packet corpus/packet.b64 --traps traps.json \
    --ndk "$NDK" --out cases > current-build.json
cmp current-build.json "$D/build.json"
```

Return the `cases` file to the Linux workspace for the run. The runner checks the exact pinned image and generated caller digests before execution. It uses a private empty QEMU interpreter prefix and disables core dumps. A different compiler build may require new review and will fail the pin.

```sh
D=experiments/hia_portable_runtime
python3.12 -IB "$D/run.py" --packet corpus/packet.b64 --traps traps.json \
    --image cases --qemu qemu-aarch64 > current-results.json
cmp current-results.json "$D/results.json"
```

Host and QEMU version strings are part of the receipt. Replaying with different host tools may change those fields. The recorded JSON is a local observation. It is not an attestation or a general machine-code verifier.
