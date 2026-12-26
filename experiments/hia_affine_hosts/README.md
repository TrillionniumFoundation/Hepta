# One affine source on configured execution endpoints

The [source](../../examples/hia_program/portable_scalar.hepta) computes
`(x * gain + bias - 1) mod 2^32`. The [builder](../../tools/build_hia_portable_scalar.py)
emits different object files for each platform. This check accepts exactly the
reviewed source, Core and object digests for Linux glibc x86-64 or macOS 13+
arm64. It links the selected object into a temporary C caller, executes the
caller and compares every returned word against independent Python integers.

Run the first command on a trusted build host, copy the bundle to a compatible
test host, then run the second command there from the same source revision.
Both commands use the repository root as the working directory.

```sh
python3 -B tools/build_hia_portable_scalar.py examples/hia_program/portable_scalar.hepta --output ../affine.zip
python3 -I -B experiments/hia_affine_hosts/check_host.py ../affine.zip
```

Use a private writable temporary directory with room for the C compiler and
linker. The harness uses /usr/bin/cc for the caller. HIA emits the tested body
directly. These observations depend on the Python build host, compiler, linker,
loader, operating system and hardware.

The [observations](observed.json) record five Linux endpoint runs and two macOS
endpoint runs for commit 6ea8a58. The controller sent the reviewed check function
and only the pinned object selected for each endpoint. It checked the process
exit status and compared input and output hashes. The CLI above reproduces the
same check from a bundle, verifying the source and Core pins before selection.
One Linux run first failed to compile the caller because its temporary directory
hit a quota. A new private temporary directory resolved the failure.

All seven completed runs agree on 729 boundary tuples and 65,536 deterministic
tuples. Endpoints can alias one machine. Neither unique device identity nor LAN
topology is attested. The checks cover the return stream of one function. They
grant no deployment permission, mobile qualification or assurance about loaded
memory. See [the separate pair validator](../hia_scalar_pair/README.md) for
the stronger macOS loaded-byte observations on the earlier source.
