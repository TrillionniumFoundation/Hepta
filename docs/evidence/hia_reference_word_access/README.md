# Complete reference VM word-access measurements

This records a finite component comparison at source commit `4821f9b8c6c0541c13276521e58c056c30078897`, tree `ef7db3a8816973dc76a817c689f1ff95ccfc0bce`. Production cold selection is unchanged by this evidence commit.

The guarded profiles replace only the original byte-loop `uint`, `get`, and `write` functions on complete valid eight-byte extents. Every fallback retains the original bounds and checked-shift behavior, including partial writes before a later failure. Both complete source inverses cover all 86 functions and metadata.

## Actual gates

| Gate | Actual result | Scope and budget |
| --- | --- | --- |
| Source authority | 7 tests passed | Complete source inverses, retained AST and metadata mutations, checked-shift authority |
| Independent native construction | 72 calls passed in 8.202849810 s | Four original seed roots; original two complete ELFs reproduced exactly; original 240+3 s |
| Native boundary comparisons | 20,384 passed in 46.410087796 s | 10,192 fixed cases per profile, complete 4096-byte pages and loaded image equality; original 240+3 s |
| Complete real-request controls | 16 passed | Four preselected requests, both profiles before and after timing; complete mapped ELF bytes checked at exec and exit |
| Ordinary real-request calls | 64 passed | Four rounds of rotated ABBA blocks, all complete stdout and stderr checked |
| Retained result readback | 80 complete outputs and 80 distinct reaped children verified | No new native execution; all 64 elapsed values independently recomputed |

The final real-request observer used 66.787128447 seconds of the original 240-second work budget. Each child retained 10 CPU seconds, 256 MiB address space, 8 MiB stack, zero core-file size and a 20-second wall limit. Cleanup remains three seconds. All calls ran on the same AMD Ryzen AI MAX+ 395, x86-64, with the observer and its children privately pinned to CPU 0; the prior affinity was restored. ASLR was unchanged.

| Frozen request | Four ABBA block speedups | Median speedup |
| --- | --- | --- |
| base, export VM with 30M instruction allowance | 3.23547, 3.23135, 3.22445, 3.24459 | 3.23341 |
| reference-core | 1.58957, 1.67091, 1.90780, 1.66326 | 1.66709 |
| reference-owned | 1.27287, 1.00756, 1.61517, 1.07741 | 1.17514 |
| reference-bulk | 1.54553, 1.50790, 1.37187, 1.52701 | 1.51745 |

`real-packet-abba.json` retains every measured nanosecond value in all 16 blocks. The shorter requests include fork/exec overhead and show more variation. These measurements do not establish a speedup for all VM programs or for an entire cold campaign. No release or whole-cold qualification is granted here.

## Reproduce the fixed inputs and comparison

The original requests come from the complete successful cold transport archive retained for [PR #1085](https://github.com/TrillionniumFoundation/Hepta/pull/1085): artifact ID 15712278177, 422,139,310 bytes, SHA256 `8f17072daaa3da99ba8ee1ae15dd045b5a1cbf4f3709cc36ad07070b1cf1d25d`. The capture tool validates the entire ZIP, the fixed independent journal reader and all four complete selected phase journals. The base request is the sole base VM30m call. The other three requests select the largest complete original input, breaking ties by the earliest record index. Selection preceded candidate timings.

Download the native construction artifact from [run 47127831905](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47127831905), artifact ID 15734400905 (`hia-reference-word-native-construction`), 8,541,895 bytes, SHA256 `bff17d8c136bb62d2654eb36609fcaee9588bf8ea4294e80cbee46c48adfce46`. Extract it into an isolated directory. Copy its `hia-reference-word-boundaries/QUALIFICATION.json` into `hia-reference-word-native/`, beside the original `CONSTRUCTION.json`. The comparator pins both complete records and each complete ELF independently.

Use a clean checkout at exact qualified commit `4821f9b8c6c0541c13276521e58c056c30078897` for `--source`. The observer tools may be run from the newer evidence commit. The current script deliberately refuses another source HEAD or tree.

```sh
/usr/bin/python3 -B tools/capture_hia_reference_word_packets.py \
  --artifact /absolute/path/original-facae-transport.zip \
  --output /absolute/path/frozen-requests

timeout --signal=TERM --kill-after=3s 240s \
  /usr/bin/python3 -B tools/qualify_hia_reference_word_packets.py \
  --source /absolute/path/clean-qualified-source-4821 \
  --products /absolute/path/native-evidence/hia-reference-word-native \
  --capture /absolute/path/frozen-requests \
  --mapping-observer tools/hia_reference_word_mapping_observer.py \
  --output /absolute/path/new-comparison
```

The capture preserves its newly measured capture record as `ACTUAL-CAPTURE.json`, validates every stable field against the published frozen manifest, and writes that exact manifest as `CAPTURE.json`. All original input, expected-output, receipt and prefix bytes are regenerated from the pinned public archive. No candidate is executed during capture.

The mapped observer is the exact previously verified observer, imported only for its bounded `one` operation. It requires Linux memfd sealing and permitted tracing of its own child. Its complete image checks cannot be disabled. Two local attempts are retained in `local-observer-holds.json`: the primary Python lacked sealing constants, and the system Python reached an EPERM tracing refusal before executing the target ELF. Neither yielded timing data; no local speed claim is made.

## Retained prior failures

The earlier SIGABRT observer mismatch, dump-handler timeout, and checked-shift oracle error remain in their separate evidence records and commit history. The final case corpus retained the same 984,285 bytes and SHA256 `d8cdbeb4eec17894b02f110c429f1226c83587e118747cfa6aa0b21aa8ca4d42`. Each final profile produced 2,242 successful returns, 6,780 bounds failures and 1,170 checked-shift failures.

Source-author CI: [run 47127832052](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47127832052). Independent construction and boundary CI: [run 47127831905](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47127831905). The complete measured-host reports remain retained with SHA256 commitments in the public result. This commit publishes reproducible text tools and finite results; it contains no private machine archive or compiled artifact bundle.
