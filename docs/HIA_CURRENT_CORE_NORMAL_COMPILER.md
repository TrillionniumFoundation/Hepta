# Ordinary current-Core compiler construction

The explicit ordinary path now has two separate commands. The first produces
three compiler components through the existing completed-cold source builder;
the second uses those exact component products to construct the two-object
compiler. Both paths retain the existing native and representation limits.
Neither command installs the compiler, activates a provider, or runs the final
linked compiler.

## Actual inputs and outputs

Run the component producer with a compiler image and completed cold report for
the current complete source contract:

```console
python -m tools.build_hia_current_budgeted_core_components \
  --compiler /absolute/path/compiler.flat \
  --cold-report /absolute/path/cold-report.json \
  --output /absolute/path/new-components
```

Its normal source operation retains the complete HIANAM request, complete
source/image reply, compiler and cold inputs, and four real bootstrap products.
The exact three roles are current-budgeted-core-frontend,
current-budgeted-core-object and current-budgeted-core-linker. Each manifest
and image is linked to that same returned batch, source and compiler.

Select the externally reviewed SHA256 of COMPONENT_PRODUCTION.json, then run:

```console
python -m tools.build_hia_current_core_compiler \
  --components-record /absolute/path/new-components/COMPONENT_PRODUCTION.json \
  --components-sha256 FULL_SHA256 \
  --output /absolute/path/new-compiler-build
```

The source tree, original component directory and fresh output directory must
be disjoint. The command repeats the original completed-cold admission and
checks all nine retained batch originals, the real bootstrap files, the exact
three source files and all three five-field image manifests before creating
its output directory. It rejects an unsupported source domain, an incomplete
cold report or a producer whose images are unrelated to its returned bundle.

## Construction and final selection

The normal construction has seven phases: prepare, frontend0, frontend1,
object0, object1, link and inspect. The five middle component calls retain
30-second process caps; prepare and inspect retain 60-second caps. Each phase
retains the original process group, root-reap and ECHILD checks, with 3-second
TERM and 3-second KILL cleanup. These are separate phase caps, not a claim
that input hashing or all construction completes within a single 30 seconds.

The actual 127-function source is fully admitted and projected. Complete
frontend packets become the two object inputs without host repacking. Those
two actual objects become the normal linker inputs. The final inspector reads
the resulting ELF and ABI descriptor as data, including the existing symbol,
relocation and entry checks. It does not map the target or call its OS entry.

After all original process owners and complete output checks pass, the
existing prepare_compiler_manifest function validates the actual 14 required
construction files and publishes compiler-manifest.json. The ordinary
CurrentCoreCompilerSelection can consume that manifest with its external
SHA256. The f0 interface still uses three 16-byte parameter slots and a
16-byte result slot; its logical u32 return does not shrink the physical
8-byte result write. The public wrapper initializes the existing RDX stack
and depth budget; internal calls pass the saved remaining budget.

RESULT.json records construction, and BUILD_PUBLICATION.json separately
records selection-manifest publication. A publication failure does not
overwrite completed component observations or turn them into successful
publication. No produced compiler is invoked by this command.

## What the records establish

The producer and builder records establish complete input/output identity and
the observed finite construction. They do not prove compiler correctness,
all-input source-to-machine-code refinement, physical resource ownership,
termination, full-language self bootstrap, or a new compiler fixed point.

Every builder invocation captures its current complete physical source tree,
excluding only root Git metadata, and its actual running interpreter. It
rechecks source, original component files, stage inputs and loaded source file
pins. These observations do not attest executed Python bytecode, and they do
not inherit any older inode or physical-file claim.

The data controls use explicit compiler/process doubles and non-executable
image bytes. They exercise the real custody writer and complete reply decoder.
Their success is not a native component construction or a completed cold run.

## Remaining normal release work

Registering the host entry does not itself extend native source authority,
generate a new source contract, or qualify the new three HIA owners. The
normal native authority, build plan and full cold inputs must first cover the
actual current sources. The component producer continues to reject if that
real completed matching cold input is unavailable. Raw-flat publication and
default provider/installed release activation remain separate normal release
steps; this entry provides no fallback to old source pins or old component
manifests.
