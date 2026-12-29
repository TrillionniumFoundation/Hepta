# Rebuild the HIA compiler and its native Core JSON tools

Use a Linux x86-64 Hepta source checkout, Python 3.11 or newer and a completed
cold report for the same source inventory. Run at the checkout root with a
new external output directory. The report must still point to its original
qualification and B3 compiler image.

```sh
python3 -I -S -B examples/hia_native_rebuild/run.py \
  --cold-report /absolute/cold.json \
  --output /absolute/new-rebuild-directory
```

The script checks the cold source inventory, report and B3 digest. It never
starts a cold replay or writes to the checkout. The external directory retains
the inputs with changed delivery labels, all generated artifacts and the final
`summary.json`. [The recorded run](evidence.json) names the exact tested
revision, input hashes, and driver hash. Repeating qualification produces new
report hashes even when the compiler bytes agree.

## Why two delivery profiles matter

[The original compiler source](../hia_bootstrap/selfhost.hepta) is 468,872 bytes.
The [native assembly parser](../hia_bootstrap/assembly_core_frontend.hepta)
represents it as 1,170,914 bytes of Core JSON. A parser built with the ordinary
`selfhost_exec` entry exits 3 and emits zero bytes. Its 1,048,576-byte output
limit is 122,338 bytes short. The same entry succeeds on the smaller
[encoder source](../hia_bootstrap/machine_encoding.hepta). Both checks are
required. The general compiler's output limit stays unchanged.

The existing [HIA filter packer](../hia_bootstrap/native_filter_packer.hepta)
wraps the flat parser with an 8 MiB output buffer. It accepts the parser's
complete representation within the [declared frontend bounds](../../docs/HIA_ASSEMBLY_CORE_NATIVE.md).
A separate run directs parser stdout to `selfhost.size-observation.json` for
measurement only. In every actual compilation, the driver connects parser
stdout directly to compiler stdin through one kernel pipe, closes both parent
descriptors, checks both exit codes and rejects stderr. Python never relays,
decodes or reserializes the intermediate Core JSON. Native processes run with
an empty PATH. The script checks ELF headers and process wiring. It makes no
system-call trace or whole-program proof claim.

## What the two rounds establish

1. B3 compiles its unchanged source to flat B4. The original and B4 must
   match byte for byte. B4 compiles the same program with the explicit
   `selfhost_exec` module label to a standalone assembly compiler.
2. The standalone compiler builds direct reference bytes for 12 original
   sources and four variants with only the delivery label changed. These
   include both packers, both frontends, machine state, instruction selection,
   the machine plan validator, x86-64 and Arm64 encoding helpers, and both
   native u8 leaf producers. The Arm64 helper itself runs on x86-64.
3. The two HIA packers emit the parser and two [JSON compilers](../../docs/HIA_CORE_JSON_CLI_NATIVE.md)
   for flat and executable output. Each of the 16 inputs is now compiled
   through the native parser and the matching JSON compiler. The script
   compares each image with its direct reference.
4. The newly produced packer executables rebuild all three filters from the
   newly produced images. Their complete ELF bytes must match. The second
   round uses those rebuilt filters for all 16 inputs, then repacks again.
   Both rounds exercise the rebuilt x86-64 encoder on a return and all 256
   byte values moved to a 32-bit register. The emitted instructions are
   compared as data.
5. After the native runs, a separate authoring check regenerates each source
   in memory with its Python generator and compares the exact HIA assembly
   bytes. The native builds always consume the checked-in sources.

The bootstrap compiler contains its own HIA emitter. The separate
`machine_encoding.hepta` is an optional byte encoder for the direct backend.
Rebuilding it does not show that B3 calls it. The ELF and flat images have
different ABIs and digests. Only the flat selfhost image is compared with B3.

Python still owns source generation, the original B0 assembler and verifier,
the cold driver, the two initial flat-image ABI calls, process and file
ownership, label selection, packer frames and the observation checks. The
original B0 also requires GNU ld and the host loader. The later HIA packers
emit their own executable bytes. This test does not replace production
Worker selection, qualify other platforms, or establish compiler soundness.
