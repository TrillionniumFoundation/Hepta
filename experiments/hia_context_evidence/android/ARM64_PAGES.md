# Replaying the arm64 JNI entry with two emulator page sizes

Use Python 3.11 or later with `unicorn==2.1.4` and `pyelftools==0.32`
already installed. The script reads only the reviewed `hia-affine.aar` in
its own directory or in `../android/`. It pins both the AAR and the extracted
ELF to the digests from Hepta commit
`3f622aba742181d329ff87e59e1868bad097c658`. No SDK, device, network or
repository checkout is required.

From the directory containing the script, run the following commands.

```sh
python -B emulate_affine_pages.py > ../../pages-replay.json
cmp ../../pages-replay.json emulate_affine_pages.json
```

The script creates separate AArch64 Unicorn engines and explicitly sets
and reads back the 4,096 and 16,384 byte page sizes. It maps the ELF
`PT_LOAD` ranges at their page-rounded addresses with the declared R, RX and
RW permissions. Fresh memory starts at zero. The dynamic symbol table gives
the entry address for the sole JNI export. The entry receives two dummy
handles and three 32-bit parameters with distinct nonzero upper halves.

Each engine runs the Cartesian product of eight boundary values for all
three arguments. All 512 calls must return the zero-extended value
`(x * gain + bias - 1) mod 2^32`, reach the chosen return PC and retain
the initial SP, LR, X18 through X29 and D8 through D15 values. Checking D8
through D15 covers the lower 64 bits of the corresponding SIMD registers.
The vector digest is SHA-256 over successive little-endian 32-bit unsigned
tuples `(x, gain, bias, observed)` in the recorded input order, bias varying
fastest. The two runs must agree.

These checks use an instruction emulator and the reviewed native payload.
They omit the Android loader, ART, binary package verification and hardware.
The separate APK checker examines the final ZIP layout.
