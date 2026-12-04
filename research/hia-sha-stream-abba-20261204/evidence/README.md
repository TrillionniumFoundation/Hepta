# SHA-256 stream component: retained finite qualification and registered ABBA

Source candidate: [`fe44bea60685fc11ffe64de841037d61990fbf97`](https://github.com/TrillionniumFoundation/Hepta/commit/fe44bea60685fc11ffe64de841037d61990fbf97), tree `a62edd1f17b285417b239f9f62952abdcad17f00`, sole parent `b0dd70ffeb9faf3190257f13b1ecac966e357c10`. The source PR is [#1155](https://github.com/TrillionniumFoundation/Hepta/pull/1155). This evidence branch is not a product candidate.

The observer and registration were published and completely read back at [`9bd3805c6eab8c3ea9dd987955d15179f1540f3c`](https://github.com/TrillionniumFoundation/Hepta/commit/9bd3805c6eab8c3ea9dd987955d15179f1540f3c) before the only measurement launch. The default SHA stream author and generated source remain unchanged. The optional component expands 27 exact word loads and ten fixed pure scalar rotate calls. The original 1184-byte guard, all five functions, full-u64 helper domain, eight ordered byte stores, partial writes before a bounds trap, and original public/alias witnesses remain.

## Actual execution

The original source/VM controls passed 7/7. The original B3 compiled both component sources; both complete 1 MiB output buffers were checked before their selected images were used. The inherited three native test bodies passed 3/3 with no skips: 54 public cases and six foreign-alias cases, each on both images, for 120 actual ABI calls. The alias cases are foreign-pointer stress and do not grant affine ownership admission. Full public and alias VM/native observations are retained unchanged here.

The registered sparse checkout contained 3913 materialized files. Its complete file sizes, hashes, Git blobs and modes were read back against the published tree. All 3911 component qualification inputs match the earlier native controls. The additional two inputs are the complete original selfhost source and retained historical stream fixture. This establishes a source relationship; it is not whole-history or whole-cold qualification.

The measurement contains four blocks per input in original/candidate/candidate/original order. All 64 digest samples remain, including their dispatch intents, full returned output/state, exact times, and complete RX identities before and after each sample. Each sample performs the original init/update/final entries: 192 actual ABI entries in total. There were no warmups, pilots, retries, removed samples, or winner threshold. Both images used the same process, selected CPU, and input/output/state addresses. All ten canaries and complete input buffers were checked, every final digest equals the registered input's SHA-256, and all output/state bytes agree with the original image.

| Complete input | Bytes | Mean original ms | Mean candidate ms | Median of four block speed ratios |
| --- | ---: | ---: | ---: | ---: |
| stream-source | 31728 | 2.571874 | 1.566867 | 1.642526 |
| author-source | 91105 | 7.371998 | 4.496893 | 1.638800 |
| selfhost-source | 474960 | 38.350060 | 23.399725 | 1.639218 |
| original-B3 | 641344 | 51.785441 | 31.562414 | 1.640737 |

The original process owner `36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2` retained its 20-second work and 3-second cleanup intervals. The child retained 10 CPU seconds, 256 MiB address space and 8 MiB stack. Its observed interval was 2.042113499 seconds; cleanup took 16,797,233 ns and established ECHILD with no remaining direct children. The supervisor and remote job exited zero; complete durable output was read back. Mappings closed and tracked source bytes/modes remained unchanged.

Per-sample time covers the three ordinary ABI calls. It excludes setup, full code/RX reads, buffer validation and evidence publication; those worker operations remained inside the original owned interval. It does not include every outer caller/source-read cost. These four finite inputs do not measure the entire cold workload, and the ratios do not predict an end-to-end cold saving. No whole-cold, release, installation, MCP, all-input refinement, or economic qualification is granted.

## Independent retained-record readback

`verify_originals.py` executed no native code. It read all twelve version-bound original downloads in full, checked 108 public and 12 alias observations against the independent VM records, cross-related all 3911 component inventory rows and 3913 registered Git rows, joined the original owner/request SHA chain, checked all 64 intents/raw samples/observation rows and all 128 RX checks, and recomputed each block and median using exact fractions. It passed. `VERIFICATION.json` records every complete input hash and the precise scope.

The complete original owner request and compiler receipts are retained in the private execution namespace because they contain host paths. Their whole-byte hashes are retained in the readback manifest; `PRIVATE-REQUEST-READBACK.json` is explicitly a projection, not an original request. The complete 3911/3913 source inventory files are also retained there; their complete hashes are in the manifest. The checker requires those originals to repeat its entire custody verification. This public text evidence provides the original raw RX/timing/native/VM observations and original owner receipt without uploading machine paths, environment files, binaries or a machine archive.

`FAILURES.json` preserves the earlier commit-reconstruction, local transport, sparse-checkout, sidecar, alternates and read-only download failures. None is erased or reclassified as a successful measurement. The two early staging attempts predate the explicit no-local-staging instruction; the final registered checkout used no local git add or commit. The only measurement job was `1a24038fd48-e37d-8914`.

To repeat the complete read-only check with the retained original evidence tree and sibling registered observer files:

```sh
python verify_originals.py --originals /path/to/retained/evidence --output /path/to/new/readback.json
```

The product source remains opt-in and independent. Connecting it to a new cold candidate requires an explicit caller relationship, normal source production, and the unchanged original cold gates.
