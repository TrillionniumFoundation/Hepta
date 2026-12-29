# Rebuilding the 62 retained role programs across two HIA compilers

[The reverse bootstrap](REVERSE_COLD.md) produces two compilers from
the same pinned Linux x86-64 seed. One runs on x86-64. The other is the
original c3 for Linux AArch64. [This replay](reverse_corpus.py) checks
their AArch64 output against one another and the earlier
[physical cold runs](../hia_a64_cold/README.md). The new AArch64
observations are from QEMU Linux user mode 10.2.1 on x86-64.

## Replay

Use a clean ROOT at `a3b05d17d91020620cb13b0b07c62a414d56752e`,
the word experiment directory as WORD, and the retained output from
`reverse_cold.sh` as REV. Use Python 3.12 on Linux x86-64 with an
executable private temporary directory. The two checks are offline.
They load no installed Hepta service state and follow no returned
action. Only fixed images with known identities can be started.

```sh
python3 -IB "$WORD/reverse_corpus.py" --hepta "$ROOT" --reverse "$REV" --emulate >reverse_corpus.json
python3 -IB "$WORD/reverse_sparse.py" --hepta "$ROOT" --reverse "$REV" >reverse_sparse.json
cmp reverse_corpus.json "$WORD/reverse_corpus.json"
cmp reverse_sparse.json "$WORD/reverse_sparse.json"
```

Omit `--emulate` for cross-compilation alone. This leaves the AArch64
execution field null. The second command always needs QEMU.

## Cross-compilation and entry coverage

The [roster](../../docs/evidence/hia-native-f94386a/roles.json) covers
62 pinned HIA files, 64 roles, 2,112 functions, 28,174 blocks and
8,209,909 source bytes. The input and product digests are checked against
[the earlier compiler calls](../hia_a64_cold/corpus.json).
The [combined result](reverse_corpus.json) records 248 native x86-64
compiler processes and 248 matching AArch64 calls in 11 guest processes.
All 248 products agree byte for byte, totalling 40,815,168 bytes per
compiler. The shared ordered trace is
`612cc5fd6718e5c6bb2daf5c0e3bb36d1b576195a9ddae05f5704202bd8041dd`.

| AArch64 product | Files per compiler | Total bytes |
| --- | ---: | ---: |
| SSA packets | 62 | 11,712,888 |
| Machine text | 62 | 8,861,144 |
| ELF relocatable objects | 62 | 8,903,408 |
| Static Linux executable images | 62 | 11,337,728 |

Each text body must occur identically at byte 64 of its ELF object and
byte 8192 of its executable. The checker also reads the ELF machine,
section and load headers. These local checks supplement the complete
file digests.

The 62 guest-built images run the four [retained inputs](../hia_a64_cold/probes.json)
each. They are empty bytes, an empty JSON object, a JSON tools/list line
and a 32-byte ascending sequence. The 248 calls take 83 processes.
There are 220 ordinary returns and 28 expected exits with status 86.
Only 50 ordinary calls modify the output region, of which 46 also
return a nonempty body. An ordinary return need not represent a
successful protocol operation.

Each guest batch must match the original wire digest. The check reads
back the loaded HIA text before and after each returning batch. An
expected guard exit has only the first readback. Fresh times must be
positive and within bounds. The checker substitutes the recorded times
in a separate response copy and requires its complete digest to match
the original. No fresh timings are claimed as hardware measurements.

## Why 28 calls exit and what the larger ABI changes

The seven affected roles access workspace offsets above 1 MiB.
[The second check](reverse_sparse.py) repeats those same 28 exits,
then pairs each payload with the historical [sparse
caller](../hia_a64_arena/README.md). This caller exposes a 256 MiB
logical address range with only selected 64 KiB sectors accessible.
The sector lists and reference bytes come from
[the arena observations](../hia_a64_arena/results.json) and
[the extended cold records](../hia_a64_cold/extended.json).

The host reconstructs the HIA caller declarations from the pinned
[observer statement list](../hia_a64_cold/observer.py) and first
reproduces the entire original HIA source. It changes the module
name and caller description for the sparse variant, retaining
functions f0 through f41, including the assembler. The variant must
match the earlier 233,623-byte HIA source by digest. Both compilers
build it. The new AArch64 compiler then produces the seven alternate
images. For every role the SSA packet, text and object agree with the
ordinary x86-64 build. Only bytes preceding the executable HIA body
can differ. Both callers process identical application payloads.

| Fixed entry | Enabled KiB per call | Returned u32 on each input |
| --- | ---: | ---: |
| mcp_job_bridge_process | 128 | 6 |
| mcp_job_bridge_provider | 128 | 4 |
| mcp_job_bridge_status | 128 | 4 |
| mcp_request_audit_archive_query | 448 | 1 |
| mcp_request_audit_batch | 128 | 2 |
| mcp_service_dispatch | 128 | 0 |
| mcp_service_response | 128 | 5 |

[The sparse result](reverse_sparse.json) requires all 28 ordinary
returns and checks 4,980,736 bytes of accessible workspace. Its entry
trace is `6aaf60414660603eaf22b3f34abfc4d78be44dd1926c61ce79e2c466aa311e2d`.
The ordinary guard observations are retained. These are bounded ABI and
data-format checks. They establish neither a running service nor safe
workspace sizes for arbitrary new messages. There is no new device,
network, application-installation or production-selection step.
