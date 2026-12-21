# Native controller installation tools

The controller installer consumes the same ordinary release implementation as the
release command. Its accepted package domain remains HIAREL01, at most 256 members
and at most 64 MiB including framing. The two release operations remain install
and verify. Attestation and HIAREL02 are outside this contract and remain refused.

The root argument may also be a canonical `fd:N` directory capability. HIA checks
the complete decimal grammar and the descriptor range 3 through 2147483647.
The fixed syscall adapter opens "." relative to the held directory, preserving
the caller's borrowed descriptor and directory offset. Both root forms pass the
same ownership, mode, package, member, content, inventory and receipt checks.
Release selection shares that root adapter and embeds this same verifier.

## Source and build chain

`subprocess.hepta` owns bounded child execution. Its restored author and fixed
syscall adapter reproduce the checked-in HIA policy and packer. The author uses
the current adapter-binding and controller source compatibility modules.

`release_directory_policy.hepta` owns directory validation and package framing.
It is canonical HIA source, with the current 64 MiB / 256 member HIAREL01 bounds.
Its fixed adapter only performs the requested descriptor operations.
`generate_hia_release_install.py` authors both release packers from their
corresponding syscall adapters; there is one release-install policy.

Build the three executable tools into a new directory:

```sh
python3 -I -B tools/build_hia_controller_install_tools.py --output /new/output
```

The builder bootstraps B0, compiles the selfhost compiler through B1 and B2, checks
the exact fixed point, and uses B2 to compile all seven policy/packer/hash modules.
HIA packers produce the executables. Every complete adapter and payload placement
is checked independently against the resulting bytes. The output report retains
source pins, compiler receipts, native packing receipts and product identities.
Compiler wall, CPU and cleanup limits remain 20, 10 and 3 seconds per invocation;
the compiler workspace and observer output capacity remain 1 MiB.

This is an explicit component build. Its report does not grant full cold-chain,
whole-controller, Store, service, production or legacy-removal qualification.
The ordinary cold release builder retains its existing admission rules.

## Verification

The existing release installation and selection tests are unchanged. Additional
controls cover borrowed descriptors, rename stability, malformed capabilities,
directory and file identity refusal, unchanged offsets, content verification,
package equivalence and the existing member/wire boundaries.

```sh
python3 -B -m unittest tests.test_hia_release_install tests.test_hia_release_selection tests.test_hia_controller_install_tools
HIA_TEST_SUBPROCESS_EXE=/new/output/packed/hia-subprocess python3 -B -m unittest tests.test_hia_subprocess
```

The restored original controller installer qualifiers accept actual role
executables, the native runner, and these package/release tools. Their positive
request and observer limits remain 90 and 120 seconds. All 36 refusal cases retain
their 30 and 40 second limits. Source/product admission evidence for the nineteen
roles must accompany any installer result; a passing installer does not itself
recompile or qualify every role.
