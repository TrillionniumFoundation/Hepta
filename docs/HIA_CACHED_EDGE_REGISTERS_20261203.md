# Cached bulk-word edge registers: independent candidate

This candidate changes only the cached instruction path of the cold bulk-word seed backend. It has not been integrated into D4/R4 and does not carry a whole-cold or installation qualification.

## Change and preserved behavior

A parallel edge captures its first eight nonidentity source slots in RCX, RDX, RSI, RDI, R8, R9, R10 and R11. RAX handles further source slots through their original bounce locations. Both passes skip identity destinations. All source values are captured before any destination store, preserving swaps, longer cycles, duplicate sources and aliased buffer descriptors.

Only the three jump/conditional-edge calls in instruction_cached select the new helper. The original uncached emitter, source admission, resource selection, call argument staging, frame allocation and page probes are unchanged. Programs without resource 26 retain their original machine bytes. The upstream author text is pinned before transformation; unexpected upstream edits refuse generation.

The generated source is 175418 bytes, SHA-256 de386674e4eb837aba686bc67547e782621df6c6924d87f3f6a8df2d3bb73e48. Its 59 functions, 652 blocks and 2952 operations remain within the original 128/1536/8192 limits.

## Actual native controls

The original four independently pinned native assembly/projector/backend/filter roots constructed the parent and candidate backend images. The candidate was not constructed using a replacement trusted compiler.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Parent backend flat image | 212934 | ca75d6b31279e5f4f5876ed2839fc38bb16814b12a8bce7b7c6f6358d0b1dd75 |
| Candidate backend flat image | 220511 | dd2c330603f13077dda90ec5be0c911aa63618a96ee40834869e924421b130c0 |
| Parent framed backend | 213423 | 38a8a5925358372252ab4fd4270b599e8f6988a5e1952af6c5451e5b01bbd575 |
| Candidate framed backend | 221000 | 036fbc32fe61d1a0e2ecfdb5bbe6e789c4c0c3097ee6ff2957ca60f10814c9b2 |

The portable qualifier reconstructs both flat images from those original roots and records every construction input/output hash. It passed:

- 512 native cases with independent Python tuple-assignment expectations, complete buffer comparisons and canaries. These cover exhaustive small mappings, 8/9-register spill boundaries, identity/cycle/fanout mappings, both branches, loop backedges, two successive calls, 2048-register frames, u64 boundaries and aliased output descriptors.
- 18 programs requiring byte-for-byte identical uncached machine images.
- 13 malformed-source refusals requiring identical status and untouched output.
- 7 short-output cases requiring the original SIGILL and exactly the complete eight-byte words written before the trap.

459 cases actually changed emitted code. The committed portable entry point was separately run after the earlier scratch controls: H job 1a23971cb7f-e37d-2002 terminated with exit 0 and complete/durable output; native construction plus all controls took 36.009 seconds, with the control loop taking 25.738 seconds. All four source-boundary tests also passed on that runtime. The source tests passed locally in 2.199 seconds.

Reproduce in a complete checkout:

~~~sh
python -B -m unittest tests.test_hia_seed_edge_registers -v
python -B tools/qualify_hia_seed_edge_registers.py \
  --bootstrap native/bootstrap/linux-x86_64/bin \
  --output /absolute/new/edge-component-evidence
~~~

## Finite same-host ABBA diagnostic

The measured component uses the actual D4 cold driver's specialized codec functions. The original author reproduced the checked-in driver source byte for byte (362157 bytes, SHA-256 122ed45fbb8a7d8c369c9a133c7ebaf67d1ff4666d4ea363d185311cd466de25). All production function ASTs remain unchanged in the component; the only addition is the existing public codec test entry with an exact 4 MiB workspace guard. The initial attempt against the unspecialized public codec stopped at an applicability assertion before construction or timing and remains retained.

Both native backends compiled that identical component. The codec flat images were 40834 bytes (e25969f4627dbf44250a61302fe200c5f4039c5b0941dc56904910370e225d80) and 38230 bytes (be304d6a39566b2a504d3c6ee7366aaae54aeaf2e0c8633f031a4ca9a79f4a22).

Inputs were the first 32 distinct ordinary chunks of at least 256 decoded bytes from the retained exact-D4 base journal. The original physical journal was 12115478 bytes, SHA-256 0620f80ee34008b2e54307c0a2c17fa534960a9f290cd085354c4144dd9f1445. Every encoded byte matched between arms; an independent decoder checked original and newly encoded chunks; both native decoders reproduced every decoded byte. Whole buffers and canaries were checked after each measured call.

The same process was pinned to CPU 0, with three warmup batches per arm followed by eight ABBA cycles (16 complete samples per arm and operation). All samples are retained. Timing covers only the native entry call; preparation, compilation, decoding checks and orchestration are outside those entry-time values.

| Mode, 32 calls per sample | Parent median wall | Candidate median wall | Candidate / parent wall | Candidate / parent CPU |
| --- | ---: | ---: | ---: | ---: |
| Encode | 15.582153 ms | 14.2247845 ms | 0.912890 | 0.912829 |
| Decode | 6.1717495 ms | 5.757216 ms | 0.932834 | 0.930359 |

H job 1a2396b9b00-e37d-1fae completed with exit 0 and complete/durable output. The configured host alias was desktop; actual metadata was node qian-qi, Linux 7.0.0-43, Intel Xeon E5-2673 v3, Python 3.12.3. The alias is not a physical-machine attestation, and affinity is not exclusive CPU ownership.

The complete report, every sample, source derivation, native construction outputs and input plan are retained under:

/home/qian-qi/HeptaRuntimeTasks/hia-native-edge-registers-20261202-2c4ada-v1/codec-edge-ABBA-v2/

Portable control evidence is under the same task directory's portable-native-controls-v1/ and portable-native-supervisor-v1/.

## Release boundary

These are finite compiler and codec component observations. They do not establish a full-cold speedup, close the CI/Desktop 180-second failures, validate other machine classes, or qualify a new common release. D4's successful ROG cold and its failed campaigns remain separate original observations. Integrating this changed native source requires a newly bound common source contract and the unchanged complete source derivation, 60 phases, 479882 nodes, installation and recovery gates. No original deadline, source count, phase or gate has been reduced.

