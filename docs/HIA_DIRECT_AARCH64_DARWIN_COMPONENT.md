# Direct AArch64 execution on Darwin ARM64

## Recorded result

The finite direct AArch64 seed backend from component commit `21e1f87c47f5f8675aba8efb1ac80557e3f7779a` executed the complete frozen 526-control corpus on configured host `mac`: Mac17,2, Apple M5, Darwin 25.6.0, arm64. The full run completed in 15.249213375 seconds. Its 507 normal returns and 19 actual SIGILL traps matched the frozen oracle observations. An additional fresh execution of the locally produced B3 compiler generated a byte-identical B4.

The scope is the existing finite unsigned HIAERW02 seed domain, including borrowed buffers, control flow, parallel edges and nested calls. The explicit signed/general-Core refusals remain part of the original controls. Linux hardware installation, Android, iOS, installed release behavior, MCP recovery and LAN-disconnection recovery remain open qualification gates.

## Target bytes and observer

The HIA-authored backend emits the target instructions directly. The independent observer comprises `tools/aarch64_darwin_observer/observer.c`, `observer.S` and `qualify.py`. Apple Clang builds the observer and an ordinary Mach-O envelope. Its target assembly contains `.incbin` directives for the complete frozen flat bytes; no target HIA source is submitted to Clang for instruction generation.

The initial observer contains 473 distinct target flats. The reader parses its Mach-O symbol and section tables and compares each entire target extent in `__TEXT,__text` with its flat input. During execution, the C observer compares the actual loaded bytes with that flat, saves the complete loaded bytes before the call and again after each normal return, and reads the actual process mapping. Every observed mapping is RX. The runtime address is checked against the Mach-O virtual address and the loaded image base. No executable-memory exception, signing entitlement or host policy is changed.

The assembly observer saves the caller state, places independent sentinels in x19 through x29, calls the six-word leaf ABI in x0 through x5, records the u32 return and all saved-register observations, and restores the original caller. It records aligned/restored SP and reads Darwin's platform-reserved x18 before and after without assigning it. Each normal return includes complete input, output and workspace bytes with both guards. Address-dependent SP and x18 are checked independently before comparing the rest of the complete observation with the frozen reference.

The main run has 508 normal returns including the additional B3 execution, and 19 trapping calls. Its 1,035 complete loaded-byte observations have also been read independently from the sealed archive. Each matches the original frozen case SHA-256 and the exact corresponding Mach-O file extent. The preliminary one-case native probe is retained separately in the same archive.

## Native fixed point

| Generation | Actual producer and next use | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| B1 | Source-derived AArch64 flat retained by the original component | 177736 | `5c657f652ecad06d7d35e6252937899af94066efaa4a6e24cb6a5f9bd7dce7c9` |
| B2 | B1 executed on Apple M5; output loaded into a newly built B2 observer | 177736 | Same complete SHA-256 |
| B3 | Fresh B2 observer executed on Apple M5; output loaded into a newly built B3 observer | 177736 | Same complete SHA-256 |
| B4 | Fresh B3 observer executed on Apple M5 | 177736 | Same complete SHA-256 |

B2 and B3 observers were built separately from their respective newly produced flat files. Their complete Mach-O bytes are themselves identical: 217256 bytes, SHA-256 `85e57fa62ffd4106b850bfb75071be3692870bac431f0bd8e8528743ccaa5629`. Separate build and actual execution records retain each input path and loaded mapping. The initial multi-target observer is 2837256 bytes, SHA-256 `c1888c61ac6c0a9870ccf0ec16a37fcce0d24324edad550ea800c9c5b8701216`.

These generations operate on the existing seed wire. General source parsing, general Core lowering and a complete target installation have separate acceptance obligations.

## Budgets and evidence

Every native leaf process retains the original 10-second CPU limit, 20-second wall timeout and 8388608-byte stack limit. The full durable job retains the original 660-second outer limit. The elapsed time above includes the complete observer run and its three ordinary observer builds; it is not a cross-machine compiler-performance comparison.

The frozen 526-input binding is 447340 bytes with SHA-256 `12de31f2655febb6ad3651495823eb9ca59281ec4735b0330f3aaf5ef8205dde`. The original QEMU/encoding evidence archive is included intact and retains SHA-256 `917eea8fe4be323386ded72bec36cfb864a7c8eeffcd1bd2e1fc3f0b001a600f`.

[The handoff record](evidence/direct_aarch64_darwin/20ed0eea1ba2.json) binds the named machine, original durable process requests and terminal results, source hashes, complete input inventory, Mach-O identities, actual loaded-byte readback and scope. [The complete archive](evidence/direct_aarch64_darwin/20ed0eea1ba2.tar.gz) is 3452008 bytes, SHA-256 `1b3ef1857c02532c0cf546bb72c39797a510fa8ff3d0254f865a5dd29beea1b1`, containing 3712 Unix members and 3175 regular files. It preserves the observer sources, all Mach-O artifacts and generated assembly, original flat/input objects, original QEMU evidence, full stdout/stderr, per-call receipts, loaded code bytes and all native fixed-point outputs. Packaging independently reread every member's complete bytes and mode.

Authoritative durable jobs on configured host `mac`:

- Capability observation: `1a2378ca1f4-e37d-9d8`.
- Native probe: `1a237a44743-e37d-b2d`, successful exit 0 and complete durable output.
- Complete original corpus plus fresh B3 execution: `1a237a4d098-e37d-b35`, successful exit 0 and complete durable output.
- Complete evidence pack/readback: `1a237a77096-e37d-b5a`, successful exit 0 and complete durable output.

## Repeating this component observation

On an ordinary configured Darwin arm64 host with Apple Clang, select a fresh output directory and the frozen original archive:

```sh
python3 -I -B tools/aarch64_darwin_observer/qualify.py \
  --archive docs/evidence/direct_aarch64_seed/20ed0eea1ba2.tar.gz \
  --output /absolute/fresh/aarch64-darwin-component
```

The script refuses another host architecture or archive identity. Build, signing, loader or mapping refusals retain their original output. The component source bytes used in the recorded run are preserved without post-run edits.

