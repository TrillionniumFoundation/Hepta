# Windows x64 scalar experiment

This experiment directly emits AMD64 instructions and a one-section COFF
object from a reverified primitive HIA v8 function. Its only target is
`x86_64-pc-windows-msvc`. The implementation is hosted Python and has no public
CLI or MCP selection. It does not change existing release qualifications.

The same scalar checker as the Apple and Android experiments accepts one
effect-free block and one unsigned result. Supported widths are 8, 32 and 64
bits. A function can have at most six parameters and 64 constants or wrapping
add, subtract and multiply operations. The Windows leaf lowerer allows at most
four simultaneously live intermediate values. It rejects higher pressure.

The first four arguments arrive in RCX, RDX, R8 and R9. Arguments five and
six are at RSP + 40 and RSP + 48. The callee may use the four caller-reserved
home slots at offsets 8, 16, 24 and 32. The code leaves RSP and nonvolatile
registers untouched, makes no calls and returns a normalized value in RAX.
Objects have one read-only executable section, no imports and no relocations.

## Reproduce

Run the portable tests from a source checkout. They inspect objects and
exercise refusals without executing generated code.

```sh
python -B experiments/hia_scalar_windows/test_scalar_coff.py -v
```

Run the native comparison on Linux x86-64 with Clang, LLD, GCC and GNU
objcopy on PATH. Use a new output directory. The test uses the repository's
fixed eleven programs and 868 input and result pairs. It does not accept
arbitrary input programs.

```sh
python -B experiments/hia_scalar_windows/qualify.py --output /tmp/hia-windows-scalar-test
```

1. Emit each HIA object directly. Build a separate freestanding C caller with
   Clang for Windows and use `lld-link` to produce a PE32+ executable.
2. Resolve each symbol with the linker map. Check all eleven function bodies
   against the original instructions and reject a deliberately altered claim.
3. Repackage each COFF section as ELF with GNU objcopy and compare every byte.
   Link separate GCC and Clang Linux callers with the Microsoft x64 calling
   convention. Each checks its loaded function bytes and all 868 results.
4. Inspect `report.json` for tool versions, selected input hashes and results.
   The output also retains the COFF objects, PE file, linker map and Linux
   callers for inspection.

The PE file is a link probe. The test executes only the two Linux callers.
Windows loader behavior, native Windows execution and application delivery
remain untested. The checks cover this finite workload and do not establish
backend refinement or safety for arbitrary programs.
