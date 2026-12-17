# Fixed two-module capacity control

The private Core profile keeps its existing limit of 8,192 source operations per module. This control supplies two modules with 4,608 and 4,635 operations, a combined 9,243 operations. It tests aggregate construction and execution without enlarging an individual compiler workspace or admission bound.

## Program and interfaces

| Module | Defined functions | Imported functions | Blocks | Operations |
|---|---:|---:|---:|---:|
| capacity_lib | 8 | 0 | 8 | 4,608 |
| capacity_entry | 9 | 8 | 11 | 4,635 |
| Combined | 17 | 8 resolved imports | 19 | 9,243 |

The library exports f1 through f8. The entry module defines f0 and f9 through f16, imports the eight library functions by their full private signatures, and exports only f0.

Each helper has 576 operations: one u64 constant and 575 dependent wrapping additions. Entry f0 loads one u64, calls every helper in order, and stores the last result. All 17 functions are reachable and contribute to the result. The complete program computes:

    result = (input + 575 * (1 + 2 + ... + 16)) mod 2^64
           = (input + 78200) mod 2^64

The same function bodies are also supplied as one 9,243-operation monolith. The two original Python admission readers must reject that monolith at their unchanged per-module operation bound. This is a data admission control, not a request to run an oversized native compilation.

The small reference in examples/hia_bootstrap/private_backend_capacity_reference.hepta computes the same formula in one function and 13 operations. Both applications use the existing three-buffer/u32 external interface. Each helper's private scalar interface is (u64)->u64 with effect mask 14.

## Generate the fixed source data

From a source checkout:

    python -I -S -B tools/generate_hia_core_private_capacity.py --output /tmp/hia-capacity-fixtures

The generator writes four HIA sources, two exact HIACPR01 packets and SOURCE_MANIFEST.json to a new directory. It does not compile or execute HIA, import the backend or produce native machine code. It asserts the complete expected byte count and SHA256 for each fixed fixture.

## Run the explicit native control

Use a complete bundle for the existing hia.core-private-slots-budget.v1-linux-x86_64 profile. The ordinary bundle checker verifies all 18 files and their complete source/object/link/image relationships before a target is selected.

    python -I -S -B tools/qualify_hia_core_private_capacity.py \
      --bundle /absolute/path/to/checked-bundle \
      --fixtures /tmp/hia-capacity-fixtures \
      --output /tmp/hia-capacity-result

The output must be new and have 256 MiB free for retained records. This explicit command makes four artifact-emission calls and eight application calls. Every call uses the existing 20-second owner plus three-second cleanup, unchanged 10 CPU seconds, 256 MiB address space and 8 MiB stack. The original source and buffer limits remain unchanged.

The four emissions produce the two actual objects, their linked private image and the small reference flat image. Object validation uses actual workspace name slices to locate all 17 function entries, then checks each complete private guard/prologue and its source-count-derived frame. Image validation checks the actual objects, complete typed interfaces and every declared relocation. Successful representation checks are not an instruction-semantics proof.

The application cases use inputs 0, 2^64−1, 2^63 and 0x0123456789abcdef. Each linked application and reference application must return 8, write exactly the expected eight bytes, preserve every byte of the remaining 1 MiB output, and preserve the entire 1 MiB zero workspace. Original child checks retain the input, code, logical slots, unused result word and sentinels. The whole linked and reference outputs must match.

There is no retry. A failed construction or application stops later calls and preserves the original records. Missing terminal records remain unconfirmed. Full postflight failure changes the overall result to failure.

## Evidence boundary

The recorded data-only control has passed: the complete retained bundle, both module packets, the 17-function reachable graph, both monolith refusals and four integer oracles were checked with zero native calls. Its guard recorded no denied effects, and the original owner established normal exit, ECHILD and cleanup.

The native control has completed all four construction calls and all eight application calls. Root and an independent reader checked the original 12 owner lifecycles, complete outputs/workspaces, 17 actual function prefixes and all eight typed external relocations. They independently reconstructed the complete 254,208-byte linked image from the actual objects and compared every byte. A separate finite byte-pattern review checked the actual frame sizes; the maximum was 9,888 bytes.

The complete unit took 9,411,358,361 ns in this recorded run. That is an observation for this fixed qualification workload, not a comparison with Rust/C++ or a general performance claim. The library object is 126,016 bytes, the entry object is 127,648 bytes and the small-reference flat image is 610 bytes. Complete artifact SHA256 values, the limits and the distinct review/runtime input domains are in evidence/hia/core-private-capacity-v1/actual-summary.json.

The original records and all complete frozen review inputs were retained privately and read back. The public summary contains no raw process logs, native images, local paths or physical file identities. The source fixture materializer itself was not executed as a target or as a step of the native unit; the exact six fixture byte values were independently admitted before construction.

A native pass demonstrates this fixed aggregate program and four concrete runtime cases. It does not change the language's per-module limits or qualify every HIA feature, every input, mobile architectures, arbitrary pointer ownership, the original full-cold gate or whole source-to-ISA refinement.
