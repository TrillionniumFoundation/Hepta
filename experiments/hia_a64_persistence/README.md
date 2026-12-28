# Original HIA archive owners on Android ARM64

Two physical Android 36 runs created four private JSON receipts,
reopened them across process exits, completed one outstanding record
and rejected contradictory updates. Each run started from four text
files, built an AArch64 archive executable entirely on the phone and
launched it **24 times in fresh processes** against one isolated
directory. The directory was removed after verification. The receipts
used synthetic IDs, owners, tools, times and states.

## Original code and measured boundary

[The previous service test](../hia_a64_service/README.md) used a
memory-only archive projection. Here the complete original
`mcp_request_audit_archive_query` entry and its continuations run
unchanged. Thirteen HIA programs come byte-for-byte from commit
`c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`. Their individual Core,
source and machine-code hashes are in [first.json](first.json) and
[second.json](second.json).

| HIA roles | Responsibility |
| --- | --- |
| root, open, files, layout | Walk the private root, check held descriptors and namespace bindings |
| records, archive, write | Decode and serialize records, validate terminal transitions and publish the files |
| scan, retention | Scan and validate the hot namespace |
| archive_query, index, index_tree | Page original records, watch directories and rebuild the disposable index |
| json | Decode structured receipt and anchor data |

[router.py](router.py) authors the fourteenth HIA program. It takes
an explicit 288-byte test request, acquires an exclusive nonblocking
directory lock and sets a monotonic deadline for metadata queries.
It supplies the three-buffer calls, and translates the owners' syscall
plans, file flags and stat layout to Android AArch64. The generated
runtime dispatches only listed calls with bounded buffer offsets.
The original owners check uid, mode, links, file identities, record
contents, deadlines and archive fences. All live files belong to a
fresh test directory with mode 0700. Each real query opens a temporary
index inode, performs page I/O and sets directory watches on the held
test descriptors.

The initial physical [pilot](pilot.json) stopped during the later
renaming control when a file had never appeared. The diagnostic
[repeat](pilot2.json) preserved the [first failing continuation](pilot2.txt).
The kernel refused `linkat` with errno 13 during anchor publication.
Both failed trials cleaned up and remain excluded from success counts.

For the successful native route, the adapter maps the writer's
new-file publication pair to same-directory
`renameat2(RENAME_NOREPLACE)` and an explicit
`fstatat(AT_SYMLINK_NOFOLLOW)` check for ENOENT at the staging name.
Only the expected follow-up from that writer and the same directory
descriptor and path slot can consume the completion. A new object
under the old name causes refusal. The original file and directory
fsync calls still execute. An accepted terminal change uses ordinary
same-directory rename. The adapter needs no extra permission.
Intermediate two-link crash recovery remains outside this test.

## Layout and digest generation

The [source bootstrap](../hia_a64_awk/README.md) starts with four
plain-text files and reaches three byte-identical native generations.
The second transfer brings the HIA sources, requests, digest pins and
shell driver. It contains no executable or object. Generation 3
compiles the original HIA `examples/hia_bootstrap/sha256.hepta`, the
[HIA layout program](mobile_link.py), the router and all 13 owners.

On Android the compiled HIA SHA-256 program reads every full emitted
fragment. The shell frames the observed byte counts and 32-byte
digest results. The HIA linker checks them against the ordered pins,
computes cumulative target addresses, emits the AArch64 move pairs
and dispatch branches, resolves fixups, and writes the complete
8,192-byte ELF prefix and three extent words. The shell concatenates
the prefix and bodies and uses the returned padding length. The
whole ELF must match the independently computed reference before
execution. Two on-device controls require a bad extent and a changed
digest to leave output untouched. The host supplies trusted source
identities and expected digests. Reference image encoding and the
shell's independent checks remain part of this qualification.

| Fixed product | Value |
| --- | ---: |
| Service source bytes | 1,470,658 |
| Functions / Core operations | 416 / 27,080 |
| AArch64 body bytes | 1,531,632 |
| Static ELF bytes | 1,572,864 |
| Second transfer | 42 files, 1,664,626 bytes |
| Service observations per run | 85,744,538 bytes |

The static ELF SHA-256 is
`629642e5885e161c728f1e9adff75f73d76d287906c24504b07ca84e6af9aacd`.
All native calls report the full loaded HIA bytes before and after
execution. The observer checks mapping permissions, ABI sentinels,
stack alignment, input stability and guard bytes.

## Durable behavior

1. Four separate processes create receipts under the HIA v11 archive.
   Independent SHA-256 file observations cover all four original
   on-disk JSON files. Fresh processes read back complete records.
2. The first owner sees three records across two pages. The second
   owner sees one. A foreign cursor is refused. Usage reflects one
   completed, one unknown and one failed record for the first owner.
3. Another process changes the unknown record to completed. A new
   reader checks every record byte. Repeating completion performs no
   write. A contradictory terminal state, a changed owner, duplicate
   publication, a missing record and an expired query are rejected.
4. A controlled temporary filename change makes the filename conflict
   with the receipt ID. The original archive query rejects it. After
   the name is restored the final page and usage report reflect two
   completed and one failed record for the first owner. Only the
   intended third JSON file changed its SHA-256.

| Measured interval | First | [Traced run](trace.json) |
| --- | ---: | ---: |
| Source boot and generations, wall seconds | 27.165 | 27.443 |
| Upload, build, tests and observation return, wall seconds | 10.438 | 12.229 |
| 14 HIA fragment digest calls, sum of native ms | 3,411.659 | 3,421.535 |
| 24 archive processes, sum of native ms | 97.396 | 97.595 |
| Terminal update, native ms | 7.238 | 6.652 |
| Fresh read after update, native ms | 2.010 | 2.624 |

Native intervals include the tested HIA execution and its filesystem
operations. They exclude the loader, the observation protocol, ADB
and host verification. The second run traces one Python process, 60
Git commands and 66 ADB commands. No app installation, production
service, personal file, credential or system setting is involved.

The direct fixture starts at the audit owner boundary. It exercises
archive and usage semantics outside JSON-RPC transport. Authentication,
the live MCP scheduler, simultaneous writers, a power-loss test,
the sharded v12 layout and remote Worker operations remain separate.
The files survive process teardown during each run. They are removed
after the experiment, so this measures no reboot or long-term retention.

## Reproduction

Use the integrated experiment tree and an independent immutable
historical checkout at the commit above. The two offline commands
verify the complete chain of retained evidence and negative checks.
The root-assisted commands reconstruct each measured stream byte
for byte and exercise alternate layouts with the checked interpreter.

```sh
D=experiments/hia_a64_persistence
python3 -IB "$D/verify_persist.py"
python3 -IB "$D/test_evidence.py"
python3 -IB "$D/verify_persist.py" --root "$ROOT"
python3 -IB "$D/test_linker.py" --root "$ROOT"
```

The physical replay uses the same previously authorized manifest,
device binding and isolated output rules as the source bootstrap.
Use a fresh output path outside the pinned checkout. The traced run
requires Linux strace. The ordinary entry is `run_persist.py`.

```sh
python3 -IB "$D/trace_persist.py" --root "$ROOT" --manifest "$MANIFEST" --output "$OUT"
python3 -IB "$D/verify_persist.py" --root "$ROOT" --compare "$OUT/results.json"
```

All replay records omit host paths, device serials and boot identifiers.
The counted fields retain numeric state transitions and syscall totals.
The pinned observations and derived references provide local replay
checks. Independent remote attestation falls outside this experiment.
