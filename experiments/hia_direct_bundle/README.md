# Rebuild the three direct MCP executables from HIA

[Two](first.log) [Linux runs](second.log) produced the three original direct
executables using a native compiler seed and HIA assembly. The second
machine rebuilt all 62 flat images and 62 relocatable ELF files locally.
No executable or object from the first machine was sent for that run.
Each machine used its own previously verified copy of the same G3 compiler.

| Application | Components | Packer cases | Output bytes |
| --- | ---: | ---: | ---: |
| Job bridge | 18 | 4 | 2,347,851 |
| Request audit | 21 | 27 | 2,215,967 |
| MCP service | 24 including both earlier applications | 4 | 9,586,525 |

[Direct compilation](../hia_wide_direct/README.md) establishes the 62
component identities and the separate bounded calling convention.
[The shell driver](build.sh) copies pinned inputs into a new directory
and verifies all seven [HIA sources](sources.sha256). It runs the
budgeted compiler on these and the original SHA-256 application. All eight
[compiled images](inputs.sha256) must match before use. The HIA
[transport](transport.hepta) produces a length and image frame. Five
HIA filter packers write standalone Linux commands for the three
applications, the [record framer](framer.hepta) and the hash program.
All five [frames and executable identities](built.sha256) must match
before any of those commands runs.

The framer constructs little-endian length records from actual bytes.
For a group it checks the role count, each extent and the end of the
last component before copying. The byte limits are 1 MiB for direct
component images and 16 MiB for each already-built application. The
HIA hash command digests the two applications for the final packet.
The host independently checks both 32-byte results. The shell selects
the [ordered components](groups.list), pipes their bytes and compares
the packet and ELF digests to the independently [observed packers](../hia_wide_direct/package.json).
No host compiler, assembler, linker or Python producer runs in this build.

The original 35 packer calls include 32 refusals. Each failure must
exit with code 2 and leave both stdout and stderr empty. Extra tests
exercise truncated and trailing frames and [boundary inputs](boundaries.sh).
The command replay checks process behavior. The original independent
owner still provides memory and file checks. The [offline author](author.py)
generates HIA source using the pinned native filter template. The
transport accepts 64 MiB on stdin. Each packer has its original output
and scratch limits. The service limit here is exactly 9,586,525 bytes.

The second machine checked the new service against seven original
responses before privately installing the modular service, switching to
the new build and rolling back. All 21 launches reproduced the previous
[selection record](../hia_wide_direct/swap.json). The scope is discovery,
refusals and readback of empty state. This does not exercise live Worker
migration, deployment to a public service or a replacement for the host
admission and verification layer.

## Rebuild

Use absolute paths. ROOT points at the original clean eab6106 checkout,
SEED at the reviewed G3 compiler and D at this directory. Start the
following sequence from the checkout containing these experiments.

~~~sh
set -eu
D="$PWD/experiments/hia_direct_bundle"
W=$(mktemp -d)
bash "$D/../hia_wide_direct/native.sh" "$ROOT" "$SEED" "$W/direct"
bash "$D/build.sh" "$ROOT" "$W/direct" "$W/products"
bash "$D/boundaries.sh" "$W/products" "$W/bounds"
~~~

To check the source author separately, run the following commands.

~~~sh
python3 -IB "$D/author.py" "$ROOT" "$W/sources"
(cd "$W/sources" && sha256sum -c "$D/sources.sha256")
python3 -IB "$D/../hia_wide_direct/audit.py"
python3 -IB "$D/audit.py"
~~~

For a private release replay, set ARTIFACT to `$W/products/service.elf`
and follow the [receiver instructions](../hia_wide_direct/README.md).
The second transcript omits the absolute staging path.
