# SDK replay for editable portable HIA

One source and its other spelling go through the offline kit. Each run builds all five objects and the C header twice. The checker requires identical Core hashes, headers and objects. It also compares the two ARM64 ELF objects. Python handles test inputs, file checks, VM observations and C test generation. The kit's pinned native HIA commands do the translation and machine emission.

## Observed scope

The 49 programs combine the eleven scalar documents in `tools/qualify_hia_macos_arm64_scalar.py` with explicit exports, fifteen flow programs, twelve read-only buffer programs and eleven mutable programs. The archived results use the Hepta source and VM at `574d910` plus the matching sibling `hia_portable_mutable` fixtures. The two original benchmark counters in the buffer set are split into single-function sources by that set's existing fixture generator.

| Profile | Programs | Returning VM cases checked on Mac | ABI error calls on Mac | VM-only traps |
| --- | ---: | ---: | ---: | ---: |
| scalar | 11 | 868 | 0 | 0 |
| flow | 15 | 1,733 | 0 | 0 |
| buffer | 12 | 333 | 24 | 24 |
| mutable | 11 | 164 | 55 | 42 |

- Both Linux preparations matched, including the 490 object builds per preparation and the complete input packet. Both final SDK runs returned identical reports from separate temporary directories.
- The macOS arm64 executable completed 3,177 calls on Apple Silicon. The compiler was Apple Clang 21.0.0, SDK 27.3, deployment target macOS 13. The normal local Apple linker emits the executable signature command. No signing identity or distribution service was used.
- Every returning buffer case compares the full read-only snapshot, the full post-call output if present, a 16-byte prefix and all trailing storage including at least 16 guard bytes. Sizes reach 65,535. The output changed in 138 of 164 mutable returns. ABI error calls cover size 1 over the maximum, null with nonzero length, and overlapping nonempty roots on the mutable interface. They also check that the test memory stays unchanged. Pointer wrap is outside this test.
- The iPhoneOS SDK 27.3 linked an unsigned arm64 dylib with minimum iOS 16 and platform ID 2. Android NDK r28b (28.1.13356709, Clang 19) built an arm64-v8a API 24 static archive and shared library with 16 KiB load alignment. The caller was compiled as C11 and syntax checked as C++17 on each target.
- The ELF and Mach-O readers compared every emitted ARM64 function body across the three SDK inputs and against each linked image. They rejected 51 Android image mutations (machine, API and one per body) plus 50 controls on each Apple target (platform and one wrong expected byte per function). No modified object was run.
- Neither mobile target was executed. This covers object bytes and SDK links. It does not establish mobile runtime behavior, packaging, device compatibility, LAN discovery or deployment. The Linux targets only had object generation and byte comparisons in this experiment.

`corpus.json` records each function's parameters, result width, block count, operations, input source hash, case digest, a returning example, byte limits, changed output count and trap categories. The example's `args` are the scalar arguments in declaration order. Its `bytes` list holds zero items, the read snapshot alone, or the read snapshot followed by initial and final writable bytes. All numbers are exact unsigned integers, including u64. Read with a lossless JSON parser. The SDK receipts also record per-symbol ARM64 text digests, image hashes and the C caller digest.

## Replay

Use a trusted Linux x86-64 development checkout, Python 3.12+, GNU sha256sum and the separately rebuilt `hia_portable_kit` archive. Its required SHA-256 is `5097662b793ccc8d4b56ade8a129d837e04fff9d71db7444f329f3bde1738bba`. From the checkout root, set `KIT` to that archive and `HEPTA` to the checkout providing the VM, tools, flow and buffer fixtures. `HEPTA=.` selects the current checkout. The mutable directory override is optional when present in that checkout.

```sh
D=experiments/hia_portable_sdk_corpus
python3.12 -IB "$D/prepare.py" --kit "$KIT" --hepta "$HEPTA" \
    --mutable experiments/hia_portable_mutable --out corpus
python3.12 -IB "$D/prepare.py" --kit "$KIT" --hepta "$HEPTA" --out edited \
    --profile mutable --source "$D/masked.hepta" --vectors "$D/masked.json"

python3.12 -IB "$D/check.py" corpus "$D/corpus-sdk.json" > corpus-summary.json
python3.12 -IB "$D/check.py" edited "$D/edited-sdk.json" > edited-summary.json
cmp corpus-summary.json "$D/corpus.json"
cmp edited-summary.json "$D/edited.json"
```

Each destination must be new. These local checks regenerate the packet and C caller, independently read the objects, check identities and match the saved receipts. They cannot establish that a second host actually ran the tests. Seven local negative controls cover the approved digest, extra compressed data, both wrong Apple platform tags, missing ELF symbol, wrong ELF format and one changed Apple instruction byte.

For live SDK replay transfer the two `packet.b64` files and the experiment's Python files to a private Apple Silicon workspace with Xcode and an Android NDK. Set `D` there to the script directory and `NDK` to the NDK root. The commands use the Darwin NDK tools under `darwin-x86_64`.

```sh
python3 -IB "$D/verify.py" --ndk "$NDK" --run-macos \
    --sha256 9eb55690b3d46f62a704b3061460cfec748b53df1b649c7c1c8ebe0768cd35a1 \
    < corpus/packet.b64 > mac-corpus.json
python3 -IB "$D/verify.py" --ndk "$NDK" --run-macos \
    --sha256 d1c634afb703f861850ded821209c5d37032f6f8e98cfa0932a8f89def69c01a \
    < edited/packet.b64 > mac-edited.json
```

The digest is over the decompressed JSON. The archive and SDK images are temporary. SDK versions and linker changes may alter image hashes. To check fresh receipts use the two new JSON files as the second arguments of `check.py`. That script accepts only the two pinned packets.

## Exercise a changed program

`prepare.py --source FILE --profile PROFILE --vectors JSON` accepts one eligible HIA source in either v1 or v2 spelling. Keep the kit's subset restrictions and use an export name compatible with both platform SDKs, avoiding C library symbols and the caller's `kit_example`. The vector file supplies a list of 1 to 256 positional argument lists. Use unsigned integers for scalar arguments and lowercase hex strings for the initial bytes of each root.

| Profile | Arguments | ABI result |
| --- | --- | --- |
| scalar | 0–6 scalars of the same u8, u32 or u64 type | Same scalar width |
| flow | 0–6 u32 values | u32 |
| buffer | readbuf, then 0–4 u32 values | u64 status and value |
| mutable | readbuf, mutbuf, then 0–2 u32 values | u64 status and value |

Scalar and flow require an explicit export. Borrowed entries omit exports. Each root expands to a pointer and a u64 byte length. Distinct storage lives for the synchronous call. A normal return has status zero in the upper 32 bits and a u32 value below. Descriptor errors return the status above a zero value. The VM supplies expected return values. For borrowed calls a local copy of the VM observation function captures postimages at its digest boundary and checks those bytes against the VM digest. The built-in scalar, buffer and mutable sets also check existing independent expectations. Flow relies on the VM.

`masked.hepta` is an extra editable loop with read, write, branch, bitwise and wrapping arithmetic operations. It updates the shared prefix length of two separate buffers, computing each new output byte as `old XOR (input AND low8(mask))`. It adds the updated bytes to the seed modulo 2^32 and preserves the output suffix. The four rows in `masked.json` exercise empty, equal and unequal lengths plus unsigned wrap. They contributed 10 extra object builds, four Mac returns, three changed outputs and five Mac ABI error calls. `check.py` independently computes those four postimages and sums. These results are kept separate from the 49 programs.

The custom path uses the same SDK command with the digest independently approved for that build. Omit `--run-macos` to link and inspect without launching the resulting executable. Only use trusted inputs throughout. The digest binds artifacts to a review and cannot replace that review. The harness does not sandbox native code. A program exceeding the four-million-step VM budget, lacking any returning vector or producing an oversized packet is refused. The decoded packet limit is 32 MiB and its encoded limit is 2 MiB. In the main corpus 62 bounds and four overflow traps were checked only in the VM and direct models. Native trap behavior, transient writes, reads outside the intended ranges and behavior on untested inputs are outside this evidence.
