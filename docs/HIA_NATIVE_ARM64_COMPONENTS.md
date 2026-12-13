# Current native ARM64 component integration

The native continuation now preserves the four ARM64 HIA owners from the
reviewed integration `91aeb72764dd693ca727f4ba28dbb06adc572855`. Their complete
source bytes, original component tests and authoring inputs were recovered by
Git blob identity. The current common builder remains authoritative; only four
explicit candidate entries were added.

| HIA source | Responsibility | SHA256 |
|---|---|---|
| `arm64_encoding.hepta` | Ten finite A64 instruction commands | `e43a64698c83b72b85c1259e10084b02f41192466e002b51d30d1b933d13bc96` |
| `arm64_object_container.hepta` | ELF64 and Mach-O object containers | `bd5c8eeaa9afd8bcea54049acc9c0474bd63f5d4c44485c742d30bc5837736c6` |
| `arm64_scalar_lowering.hepta` | Complete scalar function lowering, names, stack slots and instruction bytes | `7971dda45b7e752beb01ed40e035757ee5ffbee8d7f189171b7450f2b76bbeaf` |
| `arm64_scalar_packet.hepta` | Raw Core JSON to the original name-preserving scalar packet | `7a8c296a6f7c9cc359fe7c8cedad0955a2c94ced80acbb097e5c871b33000e23` |

All four files live under `examples/hia_bootstrap/`. They execute on Linux
x86-64 and produce data for the two existing finite ARM64 targets. Executing a
cross encoder is separate from executing its generated ARM64 machine code.

## Reproducible component gate

Run from a complete checkout with the existing pinned Python QA dependencies:

```sh
python -B tools/qualify_hia_current_arm64_components.py --output /absolute/new/evidence-directory
```

The qualifier builds the existing explicit B0 trust boundary and actually runs
fresh native B1, B2 and B3 generations. It requires all three generations to
match the current 646,696-byte compiler with SHA256
`cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`.
That fresh B3 compiles every ARM64 owner; no retained flat image is substituted.

The gate executes all 25 original source controls for instruction encoding,
object containers and complete scalar lowering. It then executes 16 original
native component controls and the six original packet assertions under a
separately named current-component fixture. The original matching-cold packet
fixture is unchanged. Native tests use actual mapped HIA images, forbid the
retained byte producers during emission, compare both object formats with
independent existing oracles, and exercise complete refusal and input-custody
boundaries. The strict runner requires the declared inventory and rejects
skips, unexpected successes, expected failures and setup errors.

Each run records complete source, compiler, manifest and image identities and
checks them again after execution. The first development run exposed an
incomplete observer fixture (`packet_manifest` was not assigned); that run
failed and was retained. The fixed fixture reuses all original assertions.

## Qualification boundaries

This component result does not replace the original matching-current-cold,
source-distribution, installed-wheel, Worker/MCP composition, supplied-object
proof or target-execution gates. Those original tests remain in the tree.
The component report leaves whole-cold, installed-product, native-Worker,
target-execution and whole-delivery flags false. The new sources must join the
next complete native source/release generation before an installed product can
claim to contain them.

The recovered Python adapters are explicit development and independent
comparison interfaces. The complete native calling pipeline and release
registration are integrated separately; these adapters do not establish that
the final product needs Python.
