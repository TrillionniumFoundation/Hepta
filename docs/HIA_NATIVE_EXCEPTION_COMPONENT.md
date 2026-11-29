# Native HIA exception constructor component

This adds a native HIA owner for the effect sequence in
`HIAProgramRejected.__init__`, together with a CPython object transport and
reproducible original-versus-native checks. It is a staged constructor-body
component. The public Python class, ordinary wheel backend and editable wheel
backend have not been replaced by this change.

The original method comes from `hepta/hia_program.py` at
`9cd831f8d79410059ebf5cfe2821fcaa4a1e538b`. Its complete file is 46,928 bytes,
SHA256 `9ecd0fbdec86f5245d0dd7afeee94bfc1e7c55c2596f3bb7bea1077a2f5ba82d`.
The comparison extracts the original class AST without modifying its method.

## Ownership

`examples/hia_bootstrap/core_exception.hepta` supplies the operation order,
operand slots, attribute and format literals, completion, and error
continuations. Its image is actually compiled by the retained native B3 from
the run24 source-bound cold chain. No Python parser, compiler or method body is
used to execute this owner.

`hepta/native/core_exception_mechanical.c` carries borrowed Python arguments,
executes requested CPython primitives and retires owned temporaries. The
original function argument supplies only globals, builtins, the class cell and
the current adaptive instruction state. A profile guard rejects execution of
that function's Python body during each native call.

The constructor first assigns `self.code`, resolves the actual super callable,
formats code and message, joins the string, retires formatted temporaries,
calls the resolved initializer and retires its result. A primitive failure is
fed back to HIA before the carrier releases temporaries while preserving the
original Python exception object.

This transport uses the full CPython ABI on GIL Linux x86-64. It is not a stable
ABI extension. The target build pins the interpreter, every installed Python
header, the C compiler, all HIA sources and the native compiler. CPython 3.14's
exported `_PySuper_Lookup` and `_PyUnicode_JoinArray` are admitted explicitly;
the 3.12 development path implements the corresponding object primitive.
The PSF license and adaptation notice are retained alongside the carrier.

## Actual qualification

| Check | Actual result |
| --- | --- |
| Native B3 rebuild | 31,310-byte HIA image, SHA256 `d20fd17f61104fe7b053606207ad593fbae0883fc0fe0b12ef14905edabfbca4` |
| HIA state and buffer ABI | 234 actual calls passed, including every effect's error continuation, terminal reuse refusal, lengths, malformed state and canaries |
| Original object protocols | 1,124 original/native pairs passed on actual ROG CPython 3.14.4, GCC 15.2.0 |
| Development object protocols | The same 1,124 pairs passed on CPython 3.12.14 |
| Embedded image | The extension's complete embedded image equals the native compiler output |
| Target C extension | 59,256 bytes, SHA256 `437bcd46551e4229a82753bd01314aaa0c9de446671753ecb3c959479726f25b` |
| Input custody | 30 frozen inputs, 949 retained harness members and the 8 additionally imported harness sources remained unchanged |
| Complete evidence | 165 members / 24,823,781 original bytes, all read back on the target and independently on the local machine |

The object domain includes the 23-by-23 ordinary code/message combinations and
33 object protocol cases, each with cold and separately warmed original
metadata. It covers Unicode and surrogates, unusual scalar and container
values, format subclasses and destruction, custom MRO descriptors, overridden
super globals, changes during attribute assignment, reentry, class-cell
changes, proxies, error metadata and preserved exception identity. Warmed
metadata is prepared by the original function before the native observation;
this does not qualify native evolution of the adaptive cache across a series
of calls.

The buffer ABI requires disjoint input, output and work regions. The input is
32 bytes, output at least 64 bytes and execution work exactly 32 bytes. Literal
queries leave work unchanged. An invalid request leaves output and work
unchanged. Successful execution returns one requested effect at a time; the
caller must return success or the actual primitive error before advancing.

## Retained failures and limits

The original failures remain in the complete archive. They led to these real
corrections:

- An empty class cell must populate `NameError.name`, not only its text.
- Specialized super method lookup can keep a descriptor and a separate
  receiver. Binding it early changes both formatting order and the eventual
  proxy error.
- Optional `__class__` lookup must preserve a swallowed `AttributeError`'s
  `name` and `obj` fields; ordinary attribute lookup changes those fields.
- CPython 3.14 moved full-ABI declarations out of public headers. The target
  now admits actual exports and uses the pinned declared code-object layout.

Two earlier target attempts stopped at a missing qualification harness path;
another stopped at C compilation. They are not counted as object protocol
failures or passes. The prepared v2 input was not launched.

The public callable's binding, complete traceback frames, reference-count
observations, GC scheduling and native adaptive-cache evolution remain open.
`VerifiedProgram`, `HIAProgramMachine` and the general native value graph to
Python-object bridge also remain separate work. No result here authorizes
retirement of the existing public import library, and the existing full cold
gate is not claimed to cover this newly added owner.

## Reproduce

From a complete checkout, compile the checked-in HIA source with a separately
admitted native compiler and run the original controls:

```sh
python3 -B tools/qualify_hia_core_exception_build.py \
  --root "$PWD" --compiler /absolute/path/B3.flat \
  --compiler-sha acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9 \
  --output /absolute/new/path/build
python3 -B tools/qualify_hia_core_exception_policy.py \
  --image /absolute/new/path/build/core_exception.image.bin \
  --output /absolute/new/path/policy
python3 -B tools/qualify_hia_core_exception_objects.py \
  --source hepta/hia_program.py \
  --extension /absolute/new/path/build/_hia_core_exception_mechanical.cpython-314-x86_64-linux-gnu.so \
  --output /absolute/new/path/objects
```

The source-pinned target replay in
`tools/qualify_hia_core_exception_target.py` records its original host paths and
complete custody checks. It is an evidence replay, not the default product
builder. Every output path is exclusive. Reports and complete compressed
object/ABI observations are in `docs/evidence/native_exception/`.
