# A1 source preparation and exact installation environment

## Scope

This evidence records source preparation for Hepta A1
`bdf1e4e357fc051f9514582e2d67420f3a8ef19d`,
tree `c79c70658960baca45dfdca17556ec4d657b0edf`, on the named
operator host `ai395`. It is **not** a frozen F release, a derived D delivery,
a whole-cold qualification, a native default installation, or a completed MCP campaign.

A1 preparation eventually passed every original preparation stage. No A1 F
was published and no D derivation was started. The next common source must include
the independently discovered native worker admission-frame and JSON builtin-identity
fixes before the formal A2 → F → D chain. This bundle does not substitute preparation
success for those production semantics.

## Actual attempts

| Preserved run | Durable remote job | Outcome |
| --- | --- | --- |
| `common-a-bdf1e4-author-v1` | `1a2470b6a15-e37d-10a0f` | Original worker-authority capture refused six Python source files created with mode 0600 under inherited umask 077; the contract requires 0644. |
| `common-a-bdf1e4-author-022-v1` | `1a2470fb5f7-e37d-10a55` | Normal umask 022 fixed custody. Worker authority passed. The later native-contract producer exited 127 because the official privately extracted Python could not find libpython under the production empty environment. |
| `common-a-bdf1e4-author-selfcontained-v1` | `1a2471e635d-e37d-10b50` | All five original steps passed: source capture, strace preflight, preseed, preparation, and product capture. The preparation call took 118.636437414 seconds. |

The final attempt retained the entire current native source authority:
**1,910 paths, 60 phases, 479,890 plan nodes, and the original 180 seconds
work plus 3 seconds cleanup budget**. The preseed used freshly extracted original
seven roots for all 14 sources and 53 calls. Passing this source-preparation
pipeline is distinct from executing the final 60-phase cold qualification.

The original seven-root carrier is
`10d5d035788cf61cad9db5cb83063d4d0e777fa7`, whose sole parent is
`5622dafbcfa10ad0c6f99214994ee7dcf71523e0`.
Each attempt contains its exact root receipt, original bytes, and Git custody evidence.

The final normal author changed these three tracked files:

- `docs/HIA_SELFHOST_CORE_SUPPORT.json`
- `examples/hia_bootstrap/cold_report_admit.hepta`
- `examples/hia_bootstrap/source_release_cold_admit.hepta`

Its complete binary Git diff has 470,291 bytes and SHA-256
`94650226cb68ec6cf8cad47fb2b4390df17744e6c237f715ef2e2d26d0b98ad7`.
The preparation report's `changed_sources` field lists two of these; the preserved
actual Git status and complete diff retain the third. These generated changes
remain A1 preparation evidence, not an A2 product.

## Exact interpreter environment repair

The original official artifact was retained without modification:

- Repository: `actions/python-versions`
- Release tag: `3.12.14-31661455385`
- Release asset: `python-3.12.14-linux-24.04-x64.tar.gz`
- Size: 95,088,884 bytes
- SHA-256: `5a03168292516f6dd6dcf630f4bf5369b108abd7c699a7e1db37f1e622257fff`

The original executable's loader path names
`/opt/hostedtoolcache/Python/3.12.14/x64/lib`.
The production native launcher intentionally starts its observer/interpreter with
`env={"PATH":""}`, then executes native code with that same empty environment.
The original private extraction needed `LD_LIBRARY_PATH`, which the launcher
correctly did not propagate. The production launcher, isolation, and checks were
left intact.

A **separate private runtime copy** changed only existing fixed-length ELF
DT_RUNPATH/DT_RPATH string slots to relative `$ORIGIN` paths. The recorded verifier
checked all 81 changed ELF files:

- All executable PT_LOAD segment bytes remain identical.
- ELF headers and program headers remain identical.
- NEEDED and SONAME strings remain identical.
- Every byte outside the explicitly identified loader-path slots remains identical.
- All 8,892 files or symlinks in the original runtime inventory remained unchanged.

The private executable still has 17,752 bytes but intentionally has a new whole-file
SHA-256:
`6be8bad82ae0606687990161a10eb6727fe15b22e411780d57fc3c8f33bba73e`.
It is not represented as a byte-identical copy of the whole official executable.

An actual `-I -S -B` invocation with the exact empty environment imported the
required standard modules and successfully started a nested invocation of the
same interpreter under the same empty environment. The observed interpreter is
Python 3.12.14, GCC 13.3.0; its OpenSSL identifies itself as 3.5.5, 27 Jan 2026.
The full report, exact script, original inventory, raw stdout, and process exit
records are included.

The first relocation attempt also remains in the archive with its original
failure: it incorrectly tried to treat packaged relocatable ELF object files as
executables. The corrected script restricts relocation to x86-64 executable/shared
ELF files and leaves other packaged data unchanged.

## Pinned installation prerequisites

A new virtual environment was created from the corrected private runtime.
Actual installation, isolated imports, and `pip freeze --all` passed with empty
stderr. The full observed inventory is:

| Package | Version |
| --- | --- |
| attrs | 26.1.0 |
| jsonschema | 4.26.0 |
| jsonschema-specifications | 2025.9.1 |
| packaging | 26.4 |
| pip | 25.0.1 |
| referencing | 0.37.0 |
| rpds-py | 2026.9.1 |
| setuptools | 78.1.1 |
| typing_extensions | 4.16.0 |
| wheel | 0.46.3 |

The 194-byte freeze output SHA-256 is
`16d2edded870ddb051e5a9d3641ff8eed46b944990d261c91293114aa4cd0b90`.
This environment does not claim that an independent proof observer's Z3 dependency
is installed.

## Original default workflow preparation was actually executed

The original workflow file is unchanged:
`.github/workflows/hia-native-default-install.yml`, 3,625 bytes,
SHA-256 `ea9dd21f124487da15203fe4c24a7667cfb7fa6342ff96185671bcc1fd8e2b80`.

On a separate complete clean A1 checkout, the wrapper executed its actual private
source preparation:

- `chmod u=rX,go=` produced **8,932 mode-0400 files and 10 mode-0500 files**.
- Source directories and a fresh private TMPDIR were mode 0700.
- All 8,942 tracked file contents remained identical and Git status stayed empty.
- The original `strace`, `as`, and `objcopy` prerequisites were present.
- The original `python -B -m pip --version` probe passed with empty stderr.
- The preparation step used umask 077; the subsequent build uses umask 022,
  matching the original workflow's separate shells.

The actual preparation check took 2.093517583 seconds, job
`1a247265402-e37d-10bd8`. It did not run a native build.

The strict 0644 author-custody check is unchanged. Default installation consumes
the already authored custody archive; the observed preparation does not prove
that later installation succeeds, and no such claim is made here.

## Evidence inventory and reproduction

`original-source-preparation-records.tar.xz` contains **951 actual record files**
with **128,615,443 uncompressed file bytes**. Its 4,704,576 bytes have SHA-256
`09f9a6d706887a0facfe2fc5645cc711909567bff7b153a3382304f7fbd1a6c5`.
Every member was read back from the completed archive and compared to its
recorded byte count and SHA-256.

`original-records-manifest.json` records every member, original mode, size, and
digest. It has 229,903 bytes and SHA-256
`144d8981df81c6afadf16ea65389e6027c2c397b752db4566057c3584133e8fc`.

The archive contains the complete source capture/preseed/preparation outputs
from all three attempts; native call inputs and outputs; original root receipts
and bytes; owner reports and original stdout/stderr; exact environment scripts;
Python inventory and probes; and original durable process request/launch/exit
records. The large original official Python archive and reproducible clean Git
checkout are excluded and precisely identified in the manifest.

The three `post-run-source-diffs/` files were captured from the preserved,
unchanged attempt worktrees after their execution. This timing is explicit;
these are not reconstructed process logs. No previously lost local ABBA raw
record is manufactured or substituted into this evidence.

The included `prepare-common-source-v4.py`,
`derive-common-f-v4.py`, and `qualify-common-d-default-v3.py` are operator
orchestration, outside production authority. The derive and default wrappers are
prepared for the next normal A2-derived release; their presence does **not**
mean they executed or passed. The next run must use the final A2 source, freeze
the complete normal author diff as F, re-prepare that clean F with zero drift,
then run the original producers and original default installation gate.
