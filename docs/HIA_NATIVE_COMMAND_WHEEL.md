# Native HIA command wheel

The native wheel components build an installable `hia-core` command distribution
from the complete qualified HIA release package. HIA code owns package admission,
the dispatcher replacement, SHA-256, CRC-32, ZIP records, wheel metadata and
`RECORD` generation. The two command executables use fixed Linux syscall carriers
for their input and output; they do not launch an interpreter or another program.

The actual current 319-member release was constructed, installed with pip, and
compared with the original installed release. All 319 installed members matched
the native wheel inputs. Help, version, capabilities, catalog, unknown-command
handling, assembly checking and assembly import matched the original return code,
stdout and stderr. The complete wheel also matched an independently constructed
ZIP byte for byte. The source inputs and the original sealed package were
unchanged throughout.

## Distribution boundary

This distribution exposes native commands through the wheel's `.data/scripts`
directory. It contains no Python modules, bytecode or `.pth` files. Its filename is
`hia_core-0.3.0-py3-none-linux_x86_64.whl`; pip remains the external installer.

The existing ordinary and editable default wheels still provide the public
Python import API. Their object models, exception behavior, callable and
generator protocols, and resource lifetimes need their own native replacement
and original acceptance tests before those paths can be removed. This change
does not switch the default backend or claim that all of Hepta is now native.

The original cold qualification establishes the source-bound compiler used to
compile these new components. Its original 60 phases, 19 families and 180+3-second
limits are unchanged. The added wheel owners have the component and installed
command qualifications described here; they have not been added to that original
cold qualification.

## Source and artifact binding

The original Git commit is
`9cd831f8d79410059ebf5cfe2821fcaa4a1e538b`, tree
`c30941747226ffec2e43619d4e9b0eb1f6e19b28`. The actual native construction used the
prepared native source snapshot derived from that commit. Its 1617 input files
and native contract are different from the unprepared Git checkout. The complete
source derivation, native admission and input identities are retained in the
qualification records.

The compiler is the original current B3, 641344 bytes, SHA-256
`acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.
The dispatcher construction invokes the original HIA cold-report admission
program, verifies rejection of changed compiler and source identities, and uses
the original native source builder to reproduce B3. It first reproduces the
ordinary dispatcher exactly. It then applies the existing HIA
`source_wheel_layout.hepta` transformation and compiles and packs the wheel
dispatcher through the native source and ELF owners.

This layout step is necessary: the original dispatcher admits the sealed release
directory, while pip creates an ordinary wheel installation directory. The
original sealed directory policy remains intact. The new package changes only
the qualified `hia` dispatcher; the other 318 members keep their exact bytes.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Original package | 255824166 | `00d31b945bb70eaf1ab4bddcb69c221acf9985263a0e384049514f255b1d8132` |
| Original `hia` | 1581800 | `78383a022405c3b41871a9a54dd0e429b0c94b74de3a098dea88379b5bb7061f` |
| Wheel `hia` | 1582104 | `f6f3cc2b36ba5ea1afd1e7df538260171607d2648ceb0a166185322398d34fce` |
| Wheel-profile package | 255824470 | `a600d461aec32a2377b3fb9933b123d8bddfc188e90547d0d3cceb354b116c8b` |
| Installed command wheel | 255904480 | `da3645959f2b41d07fffdd4b56edd86e0bbda13a6fdfcd29162ad070634c3e47` |

## Native components

| HIA source | Responsibility |
| --- | --- |
| `native_wheel_release.hepta` | Authenticate the original release and both dispatcher hashes; replace exactly `hia`; preserve every other byte; adjust the original release envelope when its size crosses the existing threshold. |
| `native_wheel_release_packer.hepta` | Emit the standalone release-transition ELF with the fixed syscall carrier and the compiled HIA owner. |
| `native_wheel_archive.hepta` | Admit the complete release package; sort ZIP entries; compute SHA-256 and CRC-32; write wheel metadata, `RECORD`, local entries and the central directory. |
| `native_wheel_request.hepta` | Decode the archive command's argument and input frame. |
| `native_wheel_packer.hepta` | Emit the standalone archive ELF with the fixed syscall carrier and the compiled HIA owners. |

The `.hepta` sources are compiled by the admitted native B3. The `generate_*`
Python files are reproducible source authors. The `qualify_*` Python files are
independent controllers and oracles. The final command payloads are native ELF
files produced by the HIA ELF packers. Qualification also compares the emitted
ELF bytes with an independent constructor.

## Release-transition wire

`hia-wheel-release` accepts one binary request on standard input and writes its
result to standard output. It accepts no command arguments. The fixed header is
128 bytes and all integer fields are little-endian unsigned 64-bit integers.

| Offset | Field |
| ---: | --- |
| 0 | Eight bytes `HIANDP01` |
| 8 | Operation: 0 measures, 1 emits |
| 16 | Original package byte length |
| 24 | New dispatcher byte length |
| 32 | Original complete package SHA-256, 32 raw bytes |
| 64 | Original `hia` SHA-256, 32 raw bytes |
| 96 | New dispatcher SHA-256, 32 raw bytes |
| 128 | Complete original package, then the new dispatcher |

Measurement returns 32 bytes: `HIANDR01`, new package length, member count, and
original dispatcher length. Emission returns the complete new HIAREL package.

The original package domain is preserved: at most 384 members and 256 MiB;
`HIAREL01` is used exactly when the member count is at most 256 and the package
length is at most 128 MiB. The new dispatcher is between 176 bytes and 4 MiB.
The maximum request length is therefore 128 + 256 MiB + 4 MiB = 272629888 bytes.
Data members may be empty. Executable members have mode 0500 and the admitted
ELF prefix; data members have mode 0400. ELF-prefix checks cover the transport
shape. The separate source and compiler qualification establishes artifact
identity.

Names, duplicate names, modes, envelope limits, exact input length, all three
hashes and output capacity are checked before any output is written. The direct
buffer ABI requires disjoint input, output and workspace views. The workspace
is 256 KiB. Its error results are `0xffffffff` for invalid input,
`0xfffffffe` for short buffers, and `0xfffffffd` for a digest mismatch. The
standalone carrier maps argument, admission and I/O failures to process exit
statuses 64, 65 and 74.

## Wheel archive command

The archive executable consumes a complete source-bound wheel-profile package:

```sh
hia-wheel-pack --package-sha256 "$package_sha256" \
    < wheel-profile.hiapack \
    > hia_core-0.3.0-py3-none-linux_x86_64.whl
```

The supplied digest is checked against the complete input before wheel output
is written. The archive uses stored ZIP entries and deterministic metadata. It
rejects Python module, bytecode and `.pth` member names, duplicate names, invalid
modes, truncated packages and packages outside the original release envelope.

The direct archive ABI uses `HIANWQ01`, an operation field, a package length,
32 raw SHA-256 bytes, a zero reserved word and the complete package. All input,
output and workspace buffers must be disjoint. The standalone executable owns
that separation with independent regions in its fixed mapping.

## Validation and reproduction

The checked-in HIA owners can be built by the explicit compiler-qualified
controllers. Supply an exact admitted compiler file and its full SHA-256; use
fresh output directories:

```sh
python3 -B tools/qualify_native_wheel_build.py \
    --root "$source" --compiler "$b3" --compiler-sha256 "$b3_sha256" \
    --output "$archive_build"
python3 -B tools/qualify_native_wheel_release_build.py \
    --root "$source" --compiler "$b3" --compiler-sha "$b3_sha256" \
    --output "$transition_build"
```

Both commands invoke native B3 for the actual compilation and native HIA for the
ELF construction. Neither is a claim that the original Python package API has
been replaced.

| Gate | Actual result |
| --- | --- |
| Archive component | 263 native calls; 37 valid packages and 146 rejection cases; complete independent ZIP/CSV/hash/CRC comparisons and buffer guards. |
| Original package envelope | Five actual controls at the original 128 MiB and 256 MiB boundaries. |
| Archive executable | 17 actual process and installation controls, including empty `PATH`, I/O failures and exact output. |
| Dispatcher construction | 32 native calls, two negative admission controls, original dispatcher and B3 reproduced, all 1617 source inputs unchanged. |
| Release transition | 191 native calls: 128 successes and 63 refusals; full output comparisons, input preservation and canaries. |
| Transition executable | Nine actual process controls, including real address-space exhaustion and broken/closed descriptors. |
| Transition capacity boundaries | Full comparisons on both sides of 128 MiB and at simultaneous 256 MiB package / 4 MiB dispatcher maxima; a 256 MiB + 1 output is refused before any write. |
| Actual complete installation | 319 members, complete wheel byte comparison, pip installation, seven original CLI cases, full input preservation; terminal exit 0 in 50.074200351 seconds. |

`HIA_NATIVE_COMMAND_WHEEL_QUALIFICATION.json` binds the reports and retained raw
archive. `docs/evidence/native_command_wheel/current_installation.json` is the
complete target result. The replay script records the exact original target
paths and frozen inputs; its fixed output directory is intentionally create-only.
Use a new controller identity for a changed candidate, and retain any previous
failure. A source or output-directory mismatch is a refusal, not a new success.

The earlier sealed-layout installation failure, native compiler parameter-limit
rejection and controller preflight failures remain separate records. The native
limits and original cold/public gates were not changed to make this component
pass. The old Python distribution and unresolved public service qualification
remain explicit work for the final native-only delivery.
