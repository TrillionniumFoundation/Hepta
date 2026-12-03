# Native request custody for the retained SHA workspace

The original real SHA workspace gate already compiles three business modules,
installs two distinct shared libraries, and checks saved requests across the
version sequence `8, 8, 9, 9, 8`. Its replay child still reads the saved request
file through Python. This additional caller moves that runtime file capture into
the same installed native job roles while preserving the business program and
every saved request byte.

## Frozen inputs

| Input | Identity |
| --- | --- |
| Source commit | `b0dd70ffeb9faf3190257f13b1ecac966e357c10` |
| Complete source tree | `8039ff62c9faa32389578313c3dedf38d4759100` |
| Original source inventory | 8,642 files; 563,769,335 bytes |
| Installed package | 314,619,862 bytes; SHA256 `6e2de272b8e64dd40e4884652ff5dfe1aab5d85a75faad6ed3bb5e4ab5a7c848` |
| Installed controller manifest | SHA256 `6d5d04b5281f7c9bb51126dd22665a65b93fc8fab6ee9ab01482086ba74d4150` |
| Original saved requests | 465 bytes; SHA256 `664b919b40e8e2171d97468dc17144861fb7971c7226beddf0b95cb1bf223f2c` |
| Original workspace gate | 45 tests, zero skips or failures; result SHA256 `ea2c333a4fcf254a86560ac82955c5068eb901ec7127a735f9ad7b72960ae568` |
| Original five business replays | SHA256 `39c786b231de0a4de7a46fd0fff7280bcc43bcc61985eaa9904a313f72546d6d` |

The original gate covers `tests.test_hia_core_workspace_json_native`,
`tests.test_hia_core_workspace_json_cli`, and
`tests.test_hia_core_workspace_pipeline`. Its normal workspace compiler is
byte-identical to the installed `hia-workspace-compile`. The SHA test disables
the host payload decoder, module materializer, renderer, semantic checker and
code generator during native compilation. This caller consumes those exact
existing shared libraries and receipts; it does not repeat their compilation.

## Actual additional path

An audit hook rejects both spellings of the old request file. The original
replay child then fails at its actual `Path.read_bytes()` call. A second negative
control rejects an ordinary, unsealed input pipe.

The positive child changes only the original request-read statement. It requires
all four kernel input seals on fd0, reads the complete input, checks the original
465-byte extent and SHA256, and then executes the original request loop. The
complete original business body is recovered by reversing that change and
removing the explicit guard and resource-limit prelude.

The caller frames the original input with `HIAJSB01` and the complete installed
`hia-worker-prepare`, `hia-job-receipt`, `hia-job-supervisor`, and `hia-job-launch`
images. The installed `hia-job-submit` uses actual user systemd and the installed
`hia-job-entry --launch-base64` path. The execution profile is `operator`, with
`allow_detached_fallback=false`. Native submit owns durable `stdin.bin`; native
launch captures and seals the descriptor passed to the business child.

All five jobs returned their original 11 complete 256-bit digests, including the
final rollback to the first library. Every completed job was then reopened by a
new native submit process using the identical full frame. Each returned
`reused_remote=true`. Complete job file names, bytes, modes, device/inode,
ownership, link count, and modification/change times remained identical. Each
replay trace contains one submit `execve` and no workload execution or process
creation. A changed request digest returned 65 with empty output and no mutation.

Every request, exit record, and witness agrees on the exact integer protocol,
job ID and 32-digit nonce. Witnesses bind the complete exit-record SHA256. Both
logs have exact byte accounting, EOF, successful sync and complete durability.
The independent reader also compares all embedded and persisted native images
against the same installed roles.

## Limits and retained evidence

The business calls retain 20 seconds wall time, 10 seconds CPU and 256 MiB address
space. The CPU/address limits are set before the original business body. Native
submit retains the original component caller's 30-second observation limit;
terminal observation has a three-second grace. No systemd `CPUQuota` or
`MemoryMax` was requested by this additional caller. These settings differ from
the full MCP campaign and are recorded separately.

The actual producer completed in 6.948122872 seconds. This is a successful
functional observation, not a performance comparison or a whole cold-build
result. Its complete result is 83,111 bytes with SHA256
`126105befa20f4024ccf185fb3949380a6beccd3efce2145ba8dd28b6dced31f`.

The independent reader consumed all six frames, all 85 job files, 7,805,840
complete job bytes, and 331,714,029 protected input bytes. Its exact 4,156-byte
report, `independent-readback.json`, has SHA256
`4cbb3e92f1d82bb8f066ff3efabaec7bc4515d6b6901c73765b85e5412f4eed4`.
Full original reports and raw traces remain retained with the experiment. This
change publishes the exact executed producer and independent-reader source plus
the minimal path-free readback report.

## Running the retained callers

These callers deliberately require the exact retained inputs above. A different
installation or a newly produced receipt is a distinct experiment and needs its
own declared pins; it does not inherit this result.

```sh
python qualifier.py --source SOURCE --installation INSTALLATION \
  --package STORE_HIAPACK --previous-gate ORIGINAL_WORKSPACE_GATE \
  --python ORIGINAL_WORKSPACE_PYTHON --output NEW_OUTPUT

python reader.py --run RETAINED_OUTPUT --output NEW_READBACK_JSON
```

The producer source SHA256 is
`7b32f947d9f0872f7ae7ca01b3b2833ed28afb3d632379cae1a69d989b1efdce`.
The independent reader source SHA256 is
`99d1aced65bb6ed3c1f75d708f543dc96e8563667d799f196500a63e2b566ee5`.
Both completed on their retained inputs; the reader executes no native workload.

## Remaining responsibilities

This qualifies one additional runtime request-custody path through the existing
installation. The additional caller is outside that installation and does not
change the frozen release or the ordinary workspace test's default invocation.
Application-selection files, request JSON decoding, DSO hashing and loading
through `ctypes`, and initial input authoring remain host responsibilities. The
full MCP campaign, fresh-agent behavior, whole-host replacement and qualification
of a new release remain separate claims.
