# Independent A64 relocatable object and scalar text model

This component binds the exact bytes of a narrowly supported relocatable object
to the existing independent scalar text model. It accepts Core JSON bytes and
object bytes. It reads the container itself, selects its one complete instruction
section and sole strong exported function, and asks the existing model to compare
those instructions with the supplied Core function.

The success status is `matched_object_text_under_explicit_model`. It is not an
Agent proof receipt, an execution permission, a linked-image proof, or a formal
proof of this Python checker. The Agent ARM routes still report lowering
refinement as `unsupported`; their catalog, result methods and lifecycle gates
are unchanged.

## Two fixed entry points

The module is `hepta/hia_arm64_object_validation.py`:

- `validate_macho_scalar_object(core_bytes, object_bytes)` accepts the fixed
  little-endian arm64 `MH_OBJECT` profile described below.
- `validate_elf_scalar_object(core_bytes, object_bytes)` accepts the fixed
  little-endian AArch64 `ET_REL` profile described below.

Neither function accepts a producer descriptor, symbol map, caller-supplied
offset, receipt, target executable, or callback. Both inputs must be immutable
plain `bytes`. Objects are bounded at 8,192 bytes; their instruction section must
be nonempty, at most 4,096 bytes and a multiple of four. The existing text model
retains its own strict Core JSON, operation, instruction and symbolic-node bounds.

Both functions return a frozen `ObjectEquivalence`. Its evidence binds:

- SHA-256 of the entire actual object, not just its selected instructions;
- exact Core and canonical Core hashes from the existing independent Core reader;
- actual text file offset, complete text length and text hash;
- actual symbol table entry offset and index, actual object symbol spelling,
  and the corresponding verified Core export;
- the existing immutable text-model result and its explicit assumptions.

A Mach-O symbol does not contain a function-size field. Its
`declared_symbol_size` is therefore `None`. The checker submits the entire unique
instruction section to the text model. For ELF, the exported function's declared
size must equal that entire section. Neither path silently infers a smaller
function range and ignores a trailing instruction sequence.

The public API performs no file I/O, compilation, re-emission, linking, loading,
SMT query, native execution or journal publication.

## Mach-O container profile

The checker reads all fields of the 64-bit Mach header, all four load commands,
the sole section, the sole symbol, and the complete string table. The accepted
profile is deliberately narrower than the general Mach-O specification:

- `MH_MAGIC_64`, `CPU_TYPE_ARM64`, subtype zero, `MH_OBJECT`, zero header flags
  and reserved field;
- exactly `LC_SEGMENT_64`, `LC_BUILD_VERSION`, `LC_SYMTAB`, `LC_DYSYMTAB`, in that
  order, with their exact reviewed sizes and no extra command payload;
- one unnamed segment containing only `__TEXT,__text`, address zero, section
  alignment 16, regular instruction attributes, no section relocations and no
  reserved section values;
- segment file range exactly equal to the complete text range;
- the explicit macOS 13.0.0 object declaration, SDK zero and no build-tool rows;
- one external `N_SECT` symbol in section 1, with `n_value=0`, `n_desc=0`, no
  private/weak/indirect/undefined/debug symbols and no additional names;
- the exact dynamic-symbol inventory with one defined external symbol, no
  imports, indirect symbols, table of contents, module references or relocations;
- complete, nonoverlapping, aligned tables, zero padding and exact end of file.

The actual object's segment `maxprot` and `initprot` values are **7**, matching
the existing relocatable writer. The checker reports those declarations as
such. It does not rewrite them to 5, claim W^X, claim loaded RX permissions, or
interpret this relocatable object as a loaded executable image.

The object's Darwin spelling has one leading underscore added to the Core
export. All names are bounded ordinary ASCII C names. A pointer into the middle
of a string, duplicate name, unused trailing name, missing terminator, hidden
extra table or appended object is rejected.

## ELF container profile

The checker reads the complete ELF64 header and every one of seven section
headers. This is `ET_REL`, machine 183, little-endian ELF64 with version 1,
`EI_OSABI=0`, ABI version zero and zero remaining identification padding.
There is no program header table, process entry address or processor flag.

The exact seven-section inventory is:

1. the all-zero null section;
2. `.text`: `SHT_PROGBITS`, allocatable/executable declarations, alignment 16;
3. `.rela.text`: an empty `SHT_RELA` table linked to the sole symbol table and
   the complete text section;
4. `.symtab`: four ELF64 symbol records, with the first global index exactly 3;
5. `.strtab`: the complete null, `$x`, and function-name string inventory;
6. `.shstrtab`: the complete seven-section name inventory;
7. `.note.GNU-stack`: empty `SHT_PROGBITS` with zero flags.

The four symbol entries must be the all-zero null symbol, one local section
symbol, one local `STT_NOTYPE` `$x` mapping symbol at the start of `.text`, and
one strong global default-visibility `STT_FUNC`. The exported function starts
at offset zero and its size equals the whole instruction section. All
`st_other` bits must be zero, so the checker rejects variant PCS, visibility
changes and unreviewed flags, rather than only masking the visibility bits.

Every section's type, flags, address, alignment, entry size, links and indexes
is checked. Every byte range is checked against the actual input length before
it is sliced. Sections must occur in the reviewed, aligned, nonoverlapping
layout; gaps are zero and the final section-header table ends exactly at EOF.
Extended indexes, additional executable/data/note sections, aliases, weak or
indirect functions, nonempty relocations and duplicate strings are rejected.

`EI_OSABI=0` denotes a generic object convention. These bytes do **not**
independently establish Android, Bionic, JNI, application packaging or Android
runtime ABI compatibility. The existing Android producer may supply such an
object, but its target label is not an input or an authority for this checker.
The empty `.note.GNU-stack` is a file declaration, not an observation of live
stack permissions.

## Independent model and remaining trust boundary

The object parser imports only the two existing independent text-model modules
and Python standard-library modules. It does not import either object writer,
either ARM hosted producer, a producer's object inspector, or an executable
runner. It never constructs an expected production object and compares
re-emitted bytes.

The object parser's acceptance rule binds the actual parsed complete text to
the Core export. The text checker then independently decodes those bytes and
compares finite-width symbolic semantics. A valid container with incorrect
arithmetic still fails the model comparison; a semantically correct instruction
sequence with the wrong exported function name fails the object/Core binding.

The original text-model assumptions remain necessary: ordinary integer calling
conventions; valid frame and link registers; a private, aligned, nonwrapping
stack interval; little-endian A64 memory; no asynchronous exception or concurrent
mutation; and the specified limited instruction semantics. The Python decoder,
container parser, Core reader, abstract machine and rewrite implementation remain
trusted code. No metatheorem or independent proof kernel checks that code.

Successful observations keep all of these fields false:

- `formal_model_proof_checked`;
- `platform_runtime_qualified` and `abi_execution_qualified`;
- `final_image_binding`, `loaded_bytes_binding` and `loaded_rx_observed`;
- `producer_reemission_used`, `solver_used`, `native_execution_observed`;
- `execution_authority` and `global_safety_claim`.

The outer `object_binding` is true only for the object supplied in that call.
The nested, unchanged text observation still correctly reports its own
`object_binding=false`: that narrower component does not parse containers.

This component does not prove that a linker preserves the observed text, that
a loader maps it without change, that a runtime resolves the same symbol, or
that any operation has been authorized. Those require separate checked
components and admission policy. No existing unsupported Agent claim is
automatically upgraded by importing this module.

## Source controls and evidence scope

The source tests use two complete handcrafted object byte constants surrounding
six literal A64 identity words. They do not call a production emitter or execute
machine code. They exercise the two complete layouts, their actual exports,
wrong Core semantics, wrong exported names, all truncated prefixes, exact
header/command/table inventories, padding and EOF, oversized ranges, weak and
indirect symbols, variant PCS, relocations, alias strings, and immutable
non-authorizing observations.

Run the existing source gate with:

`python -B tools/run_hia_unittest_gate.py tests.test_hia_arm64_object_validation`

The previous text-model tests remain unchanged and keep their separate history.
Repository source CI contains a separate source-only step. The original
selfhost support-contract generator registers this module through its full
`hepta/**/*.py` set; this document and the new test module are explicit source
inputs. No native or formal lane is substituted or weakened.

Historical object bytes may also be read from retained, hash-checked evidence
and paired with their original Core bytes. Such a read checks those supplied
objects under this model. It does not run the producer or target again and does
not transfer an old hardware qualification to the new checker source.

### Frozen historical positive control

One additional source test consumes the actual twelve Core/object pairs from each
E81 Mac and Android qualification archive, for 24 distinct object inputs. Their
original Core bytes, object bytes, sizes and SHA-256 values are frozen in
`tests/fixtures/hia_arm64_object_validation/e81_objects.json`. The two archives
are separately identified; the same twelve Core hashes must agree across them.
The test emits compact per-object model observations and keeps all execution,
loaded-image, platform-runtime and formal-checker-authority claims false.
These are reads of historical bytes, not new producer or target runs. Old E81
hardware observations remain attached to E81, including its separate source-CI
failure history; they are not transferred to this new source tree.

## Primary format references

The implementation uses format declarations and semantics from these primary
references. It is an independent Python reader; it does not copy a producer's
acceptance routine.

- Apple XNU `xnu-10002.81.5`, `EXTERNAL_HEADERS/mach-o/loader.h`,
  Git blob `4d1b930c3dcee476538d4cb022e3cffb2d3a50e2`:
  <https://github.com/apple-oss-distributions/xnu/blob/xnu-10002.81.5/EXTERNAL_HEADERS/mach-o/loader.h>.
  The header, segment/section, symbol-command, dynamic-symbol-command and
  build-version declarations were read from this fixed source.
- The same XNU release, `EXTERNAL_HEADERS/mach-o/nlist.h`,
  Git blob `133e36b49872ef3e7201f82d6361547f83fd736d`:
  <https://github.com/apple-oss-distributions/xnu/blob/xnu-10002.81.5/EXTERNAL_HEADERS/mach-o/nlist.h>.
- ELF Object File Format 4.2, header, sections and symbols:
  <https://gabi.xinuos.com/v42/elf/02-eheader.html>,
  <https://gabi.xinuos.com/v42/elf/03-sheader.html>,
  <https://gabi.xinuos.com/v42/elf/05-symtab.html>.
- Arm AAELF64 release `2025Q1`, `aaelf64/aaelf64.rst`,
  Git blob `4bdd6cdc0486e5504fd12391a4f496b8868fa6f6`:
  <https://github.com/ARM-software/abi-aa/blob/2025Q1/aaelf64/aaelf64.rst>.
  The fixed symbol, variant-PCS and mapping-symbol clauses were read.
- The A64 instruction-model references and their narrower assumptions are
  recorded separately in `HIA_ARM64_TEXT_VALIDATION.md`.
