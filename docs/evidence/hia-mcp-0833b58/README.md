# Rust MCP over SSH on the scan-enabled compiler revision

The recorded pair is [Hepta 0833b58](https://github.com/TrillionniumFoundation/Hepta/commit/0833b58fbced0cbeac2c45b3349ad9474f9aa81d) with [hepta-runtime ea03612](https://github.com/TrillionniumFoundation/hepta-runtime/commit/ea03612e3814a02c0121e68dab66cd26e2eca0d1). [matrix.json](matrix.json) records both Git trees, the Runtime executable digest, the original 14-step chain and all nine successful SSH reports. Each report used a Rust stdio controller and OpenSSH on Linux x86-64 loopback. The private daemons exited normally, removed their ephemeral credentials and left the existing SSH configuration untouched.

## Backend and source binding

The [official cold and M3 chain](../../../tools/qualify_hia_m3_chain.py) passed all 11 cold checks in 63.435 seconds under the 180-second limit. The three cold generation digests agree. The M0 sources, four owner images and sizes, cold image, four objects, linked payload and linked executable matched the selected [producer policy](../../../hepta/hia_module_compiler_v9_producer.py). Native calls totaled 38 in M0, 175 during the three transitions, 16 during M3 installation, one for Core and two for JSON. The three controlled interruptions withheld publication. The corresponding complete runs published their manifests.

[controls.json](controls.json) pins the new x86-64 compiler and the three scan modules. The explicit SIMD option belongs to the [direct compiler API](../../../experiments/hia_scan_release/README.md). The MCP sessions used the existing native-helper, scalar and object profiles. Their scope excludes invoking SIMD scans through MCP, physical ARM testing and remote deployment.

The initial default session passed 16 checks. A separate checkout of the same Git tree failed to admit the module installation because its path differed from the original request's root. The controller returned `HOLD` before opening a transport session. The five accepted module runs consumed the original checkout and the original chain in place. They left the source and installation unchanged.

The first backend suite lacked pip for its wheel test. A subprocess also wrote Python bytecode into the checkout shared with three initial SSH attempts. The ARM, Typed and extended gates rejected that checkout and cleaned up. Their `HOLD` reports are recorded separately. Running the backend suite in a dedicated packaging environment passed all 90 tests. A fresh clean checkout of the same tree hosted the four non-module SSH profiles. No admission rule, timeout or installation binding was changed.

The four accepted non-module profiles and the first successful default run produced five different helper bundle digests. Each bundle records its own absolute manifest path. Each digest matched the original bundle bytes and the Worker installation. The path was the only differing field. All five selected the same manifest and the same 12,796-byte image with SHA-256 `1bd36398eb798e05a10e5314750959cfcc7391bc8229b6fe8137b10db6d27860`.

## SSH results

Nine profiles passed 287 checks across 56 transport sessions. The selected Worker and catalog digests agree across all nine reports. The default and Assembly v2 scenario passed 16 checks, including exact retries, separate observation keys, a conflicting request and recovery of both original Worker receipts after restart. The scalar and native slot scenario passed 44 checks. Each scalar execution path covered all 256 byte values, held leases survived rollback and released leases were refused. The Typed profile passed 18 checks. The ARM profiles passed 90 checks across 16 object scenarios with zero target invocations.

| Profile | Local Workers | MCP checks | MCP calls | Original jobs | Fresh jobs |
| --- | ---: | ---: | ---: | ---: | ---: |
| M0 | 49 | 19 | 106 | 67 | 29 |
| M0 + Core | 51 | 23 | 109 | 69 | 30 |
| M3 | 49 | 21 | 106 | 67 | 29 |
| M3 + Core | 51 | 26 | 109 | 69 | 30 |
| M3 + JSON + Core | 73 | 30 | 155 | 90 | 32 |

The five module profiles accounted for 585 domain calls and 512 distinct jobs with confirmed terminal publications. Every restart preserved the original owner. A fresh Worker returned the same retained receipt and build bytes. The five profiles emitted the same two objects. The generated complete compiler object had 126 functions, 1,520 blocks and 8,057 operations. It was never invoked.

The JSON MCP profile used pins from a second 73-process local run launched against the same newly published manifest. The official chain also ran its 73-process JSON gate. Both reports were checked independently against the SSH installation and replay records. Their report digests differ. Their word and complete compiler objects were byte-identical. The table counts the official run once.

## Reproduction and verification

Follow the [paired run instructions](../hia-mcp-20261228/README.md#reproduction) with these exact revisions and an empty private output for each attempt. Use the original chain checkout for every module path. Run packaging and native tests in a separate clean checkout with Python 3.12, pip, setuptools, wheel, jsonschema and z3-solver available. To reproduce the backend suite, set `COLD` to the official cold report and run the following in that checkout.

```bash
HEPTA_HIA_WORKER_HELPERS_COLD_REPORT="$COLD" "$P" -I -B tools/run_hia_unittest_gate.py \
  tests.test_hia_scan_simd tests.test_hia_program_native tests.test_hia_program_native_review \
  tests.test_hia_module_compiler_v9_producer tests.test_hia_worker_native_helpers tests.test_hia_mcp_matrix
```

Run `python3 -I -B check.py` inside this evidence directory to check the published digests and counts. Supply `--source /path/to/0833b58` to compare the ten measured source files against a checkout of that revision. These checks read files only.

The [report reader](../../../tools/summarize_hia_mcp_matrix.py) verified the live reports and the private archive. The matrix and controls summaries reproduced byte for byte. All 160 entries in the private archive index verified. Its SHA-256 was `497a6f8c833db3d42e93a02c09af29b4283ee655aa2f74ad5c88780c8103e680`. [mutations.json](mutations.json) records 63 rejected in-memory changes and nine successful rechecks of the unmodified reports. Private paths and operation identifiers stay in the original archive.
