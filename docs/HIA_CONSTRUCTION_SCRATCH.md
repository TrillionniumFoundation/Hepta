# Explicit native construction scratch

The native seven-stage constructor accepts an optional, one-use directory
capability for temporary publications. The original durable output owns the
installed tools, source and tool manifests, stage journals, driver receipts,
process-owner receipt and final build receipt. Selecting a scratch directory
does not move these records or qualify an earlier build under new paths.

## Public selection

Create a new, empty directory owned by the current user with complete mode
`0700`, then pass its absolute path explicitly:

```sh
python -B tools/replay_hia_native_cold.py \
  --output /durable/task/cold.json \
  --construction-scratch /scratch/task/construction
```

The same option is accepted by the native distribution coordinator and the
native seven-stage build entry. The Python provided-cold adapter exposes
`build(output, compiler, cold_report, construction_scratch=path)`. Its default
call shape and the native behavior when the option is omitted remain intact.
The PEP selector does not infer this capability from `TMPDIR` or the environment.
Each constructor needs a distinct directory; an already claimed directory is
refused even if its previous constructor failed. A qualification with a
cold-only constructor followed by two provided-cold constructors needs three
independent capabilities.

The path must not alias or overlap the source, bootstrap, frontend, cold input
or durable output. The native owner walks directory components without
following symlinks, checks current ownership and all permission bits, holds
the admitted directory descriptor and claims the empty directory exclusively.
It reopens and compares the same named directory at terminal readback.

## Native module and effect boundary

`cold_build_entry.hepta` and `cold_construction_scratch.hepta` are separately
compiled policies in one native ELF. The existing syscall carrier invokes the
second policy only after the primary policy returns `5` for phase zero or the
explicit scratch phase domain. The secondary policy never returns `5`; all
other phases refuse. Its effects return through the existing carrier.

The qualification driver's existing descriptor frame supplies two independent
directory/file capabilities. Field `+24` selects temporary publication and
child working-directory operations. Field `+56` remains the original durable
journal descriptor. This change does not remove a journal write or an fsync.
Published tool bytes still pass the original capture, hash and install checks
before the temporary copies are removed. Terminal stage directories are empty
and have complete mode `0500`.

The original limits remain 128 functions, 1,536 blocks, 8,192 operations and a
1 MiB entry-policy image. The original seven-stage owner still enforces
180 seconds of work and 3 seconds of cleanup. The post-cold source bootstrap
retains its original policy and packer.

The source authority retains every previous 1,898 entry and adds only
`examples/hia_bootstrap/cold_construction_scratch.hepta`, for 1,899 physical
entries. The seven-stage construction plan increases from 4,750 to 4,783 nodes:
31 additional orchestration nodes and two descriptor nodes. The independent
60-phase cold workload remains 479,882 nodes. These are distinct workloads;
the extra construction work has not been assigned zero cost.

## Receipts and retained evidence

The native `construction.claim` is a 64-byte `HIACSC01` record published with
mode `0400`. It names the process and admitted directory identity. The native
`construction-scratch.receipt` is a `HIACSR01` record in the original durable
toolchain directory, also with mode `0400`.

The receipt binds the source count, complete source and tool manifest hashes,
the original 128-byte build receipt, original limits, scratch directory stat,
durable directory identity, claim hash, each terminal stage stat and the exact
selected path. The native coordinator validates this record and rechecks its
held directory, named directory, stages and claim before publishing the
ordinary distribution result. The Python reader performs independent physical
readback; it does not grant native qualification.

The optional `construction_scratch` result field contains the selected path
and the pinned durable receipt. Default results do not gain this field. The
original cold report, paths and location index are not rewritten.

## Qualification boundaries

`tools/qualify_hia_cold_construction_scratch.py` compiles the two policies and
packer with an explicitly pinned native compiler. It compares the complete
legacy/default/selected output bytes, executes native cross-filesystem cases,
and tests repeated claims, directory modes, aliases, symlinks, replaced roots,
replaced stages, modified claims and injected children. Its delayed native
fixture establishes an actual mutation barrier. Failure cases must retain the
original durable journal and process-owner evidence.

The component also executes a seven-small-stage receipt fixture. Its report
explicitly says that whole cold and whole native delivery are not qualified.
`--trace` additionally requires the actual exec trace to contain only the
selected ELF pathname and descriptor-bound native children. The verified
workflow selects the compiler from its own actual cold report before running
this component. A component result never substitutes for the fresh source,
delivery, full cold, installation, MCP, restart or loaded-code gates.

## Explicit historical test inputs

The current physical wheel backend remains the complete 7,681-byte module.
The native-default history reader separately restores its fixed 5,955-byte
predecessor, then the original 4,661-byte backend. Both complete inverses and
forward replays are checked; current backend execution does not use those
historical bytes.

Two existing reference tests also require explicit current-source inputs:
the installed-resource caller uses its existing installed-resource history;
the execution-budget caller uses its existing caller-view history. The adapter
pins those complete physical sources, helpers and fixtures, then passes the
resulting values to the unchanged reference inverse. The original migration
and fixtures stay unchanged. The adapter's two-line test wiring has its own
complete inverse for the older native-default source gate. All captured files
are read again before returning, including same-byte inode replacement
controls. No physical file read is substituted with a historical projection.
