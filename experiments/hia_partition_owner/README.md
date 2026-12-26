# Experimental HIA partition-decision owner

This directory preserves the source of the completed, isolated partition-owner
experiment against Hepta commit `2f8e55e77fb12ba8011dd49affb3422886b31520`,
tree `5ca068aa936afaef4c99228b78e44cd280f50dd7`. The new repository change is a
source delivery. The execution observations below belong to the retained
Desktop attempt and its exact source bytes; publishing this directory does not
perform a new qualification.

The HIA owner makes strongly connected component and four-module partition
decisions. The host continues to parse assembly, admit Core programs, capture
the graph and weights, copy function bodies, form imports, and serialize the
workspace and audit JSON. The original host partitioner remains an independent
comparison oracle. A mismatch is rejected; its result does not replace a
rejected or different owner result.

## Retained execution scope

The complete original evidence is
[HIA_2F8_Desktop_Partition_Owner_V3_Complete_Task_Originals_20261226.tar.gz](https://chatgpt.com/library?file_id=libfile_fde3_f-0c6feac9959c8191b9d100ba03b3d02c_8da960a3c0b48191a74898256d846263&account_id=personal).
Its exact identity is 10,836,302 bytes, SHA-256
`f92a861593b2e76773c789077d17213c13b7e5d7cd4763456ca3be25bafa6f1a`.
The archive contains 724 regular members: 722 original task files and the two
custody documents. The source checkout itself is excluded from that archive;
its original source-boundary records are included.

| Observation in the original experiment | Exact scope |
| --- | --- |
| 70 native ABI calls | One fixed B3 compilation of this HIA owner, followed by 69 invocations of the resulting partition image in batches of 30, 29 and 10 |
| 32 VM calls | The fixed 22 protocol cases and 10 independently admitted Core programs |
| 9 workspaces | Actual native owner/component arrays were consumed by the existing workspace and binding interfaces; function bodies were preserved |
| 1 original module refusal | The admitted 160-function star case retained the existing 128 definitions-plus-imports limit for an individual module |
| 6 consumer rejection controls | Altered header, owner decision, output tail, scratch tail, high return bits and refusal/output consistency were rejected |
| 4 process owners | Each original owner recorded completed cleanup, leader reaping and final ECHILD; its `historical_descendant_inventory_complete=false` remains unchanged |

The experiment did not execute a compiler emitted by the partition image,
install a profile, change the ordinary default, or qualify the full native118
workflow. Whole-toolchain self-hosting remains unestablished. The raw protocol
cases are not all Core programs. `PROVENANCE.json` identifies the original
report, terminal, phase records, source pins and the generated image by hash;
the image bytes are deliberately external to this source directory.

The independent transfer record is
[HIA_2F8_Desktop_Partition_V3_Transfer_Verification_20261226.zip](https://chatgpt.com/library?file_id=libfile_fde3_f-66e461ff6d9c81918ac3eb4dc6ced418_8da960a3c0b48191a74898256d846263&account_id=personal).
Version 1 records the fixed-version reads and full member byte/hash/mode/uid/gid
comparison, together with the independent full-original review and its script.
That review made 5863 data checks, including all four owners, 70 original calls,
32 complete VM-buffer matches and independent reconstruction of every one of
the nine consumed workspaces. It did not import or execute the project. These
data verifications add no new execution qualification.

## Files and unchanged contracts

`author_candidate.py` and `partition_owner_source.py` are the original generator
and its Python authoring input. The generator selects only the pinned Builder,
finite scalar-expression helper and syntax renderer from the two original 2f8
source files. It does not import the project or perform Core/VM/native admission.
`partition_owner_candidate.hepta` and `construction.core.json` are its original
outputs: 12 functions, 170 blocks and 661 operations.

`partition_host_audit.py`, `host_phase.py` and `native_child.py` are byte-for-byte
copies of the executed source. `selected-model-cases.json` is the exact 59-case
input consumed by that execution. It contains protocol frames, not executable
machine code. All eight original file identities are in `MANIFEST.json`.

The owner accepts at most 160 functions, 1600 blocks and 10240 operations and
returns exactly four nonempty groups. Its iterative Tarjan traversal follows
the original function/edge rank, keeps unreachable functions, preserves SCC
ordering and places the sole `f0` component last. Internal calls to `f0` are
rejected. Original module limits remain 128 records including imports, 1536
blocks, 8192 operations and 12000 relocations. These per-module limits are
separate from the complete-program input limit.

The input and output headers use little-endian u64 fields. Input extent is
`64 + 16 * functions + 16 * distinct_edges`, bounded by 166464 bytes. A successful
output has `64 + 16 * functions` bytes, containing owner and component arrays.
The owner commits public output only after all checks succeed. Its 64 KiB
scratch requirement, refusal codes, sentinel tails, disjoint backing checks,
outer guards and full-RAX zero-extension checks are unchanged.

## Prepare a separate source workspace

The new helper only validates and copies source/data files. `HEPTA_SOURCE` must
name an existing, unaliased source root with the six exact 2f8 dependencies;
`PARTITION_SOURCE_OUTPUT` must name a new directory outside both source trees,
under an existing parent. Neither variable is a built-in home variable.

```sh
python3 -I -B experiments/hia_partition_owner/prepare_sources.py \
  --repo "$HEPTA_SOURCE" --output "$PARTITION_SOURCE_OUTPUT"
```

The helper checks eight experiment files and six original dependency files,
then copies ten files into a fresh private `authoring/` and `assets/` layout.
The two authoring dependencies go beneath `authoring/inputs/`, preserving the
original generator's import and file lookup behavior. The hosted phase retains
its original request-supplied source/candidate search paths. The native child
still imports only the standard library and refuses project imports.

`PREPARATION.json` remains `ready=false` and explicitly records that full source
and tool admission were not performed. It is not an execution request. An
existing output, alias, changed hash, unexpected size, shared inode or writable
input is rejected. A failed preparation leaves any already created private
partial output for inspection and does not reuse it.

To reproduce only the construction text after reviewing the prepared inputs,
the original generator can be invoked as a script:

```sh
python3 -B -E -s "$PARTITION_SOURCE_OUTPUT/authoring/author_candidate.py"
```

Its output hashes must equal the committed HIA and construction document.
This source-generation command does not establish Core admission or execution.
The original generator is kept unchanged and writes beside itself, which is
why the helper puts it in the separate `authoring/` directory.

## Requirements for any new execution

Any new VM/native attempt needs a separately reviewed request with fresh full
source and tool admission and the original process-owner protocol. The retained
B3 input is 628108 bytes with SHA-256
`fef3bd6a2f5496375ef0db88975276d9a9b8ac384fe8959d69e6f8576190ee3c`.
The native child admits only that compiler and this exact candidate source for
the compilation role. Later roles require the newly returned image and the
same attempt's reconciled compilation proof. The source directory contains no
B3/image bytes, passwords, machine-specific task paths or dispatch credentials.

The original envelope used 1200 seconds through final durable custody, outer
1260, with the first 300 seconds covering preparation. Hosted admission/VM used
240 seconds and final consumer audit 120 seconds, both inside that clock.
Each native batch used the original owner at 20 seconds plus 3 seconds cleanup,
CPU 10 seconds, address space 256 MiB and stack 8 MiB. Those limits were not
per-call extensions inside a batch. The original task-bound envelope stays in
the Library archive and must not be treated as a new ready-to-send request.

This directory changes no default, installation selector, existing production
file, current qualification request, or main-branch behavior. Its independent
source publication and any later behavioral qualification have separate
identities and evidence.
