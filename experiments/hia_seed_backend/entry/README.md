# Standalone compiler entry on Linux x86-64

Two fresh compilers processed the HIA source and built a working binary filter.
The input revisions are 4a937257d1763cead7844c905743bd5203fd2ba9 and
b348e7aa6a652750f05fb24b79fc38dbfb1e8586. Their compiler, CLI observer, process
owner, framing program and digest program have identical Git blobs. The two
machine encoder sources differ. The observer checks each consumed blob in
git-blobs.json before loading the helpers, then compares all of them again
after the run. Scope is limited to those inputs.

## What can run

The Worker artifact with SHA-256
f84ed62f275337a0aad8d69a4216116efb6791147b468d9f04f69d2f11f344f6 is an
ET_REL object with no program headers and zero entry address. Its exported
functions are f32, f66, f67, f92, f96, f97, f98 and f99. The observer reads
the object and checks its hash and symbols. It neither links nor runs it.
The inspected copy is from the c87f718 local Worker qualification and its hash
matches the 4a93725 M3 and Core receipts. No additional Worker build is claimed.

The existing CLI uses the explicit selfhost_exec profile. The HIA program
experiments/hia_agent_rebuild/agent_rebuild.hepta handles the S request.
Its output must equal the approved profile_source transformation, preserving
every byte after the module header. Each new compiler matches the reviewed
628,650-byte executable and starts at 0x4000b0. The first new compiler builds
the second. The seed is the original-cli-E3.elf output of the previously
completed c87f718 cold CLI replay. The original source digest in all cases is
30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35.

Each generation also emits a separate 628,688-byte selfhost_elf object with
only f0 exported. It has the same text bytes as the independent flat compiler
image. The separate object remains unlinked and unexecuted.

## Observations

The original CLI process owner ran 34 children with empty PATH and required
complete cleanup including ECHILD. The two generated runtime_digest executables
each matched six expected full digests, including empty input, binary input,
a 1 MiB input and a freshly generated machine encoder. The encoders have
37,233 and 39,080 bytes respectively. Four controls per compiler rejected
empty source, malformed source, more than 1 MiB of source and an unexpected
argument with no output. The owner records retain the original exit codes.
The separate trusted seed, host process ownership, source pins and comparison
oracle remain external dependencies.

## Reproduction

Use a trusted 4a93725 checkout for ROOT, the separately verified b348e7a
machine_encoding.hepta for NEW_ENCODER, the reviewed compiler for SEED and
a read-only copy of the Worker artifact for OBJECT. OUT must be a fresh
directory outside the source tree. git-blobs.json belongs next to verify.py.

```sh
python3 -I -B -S verify.py --root "$ROOT" --new-encoder "$NEW_ENCODER" \
  --seed "$SEED" --object "$OBJECT" --output "$OUT"
```

The Worker still rejects direct public resource-descriptor exports. Its
object-only profile grants no evaluation, adoption, rollback or execution.
The distinct borrowed-buffer workload.v2 route in docs/HIA_AGENT_BUFFER_LIFECYCLE.md
would require new context, a fresh build, matching claims, evaluation, lease
and rollback evidence. That agent lifecycle, Rust MCP transport, SSH and
production activation fall outside this CLI run.
