# Explicit native HIA text to two-module machine code

`tools/hia_native_budgeted_core_pipeline.py compile-source` joins existing normal
components in one invocation. It retains the full same-source native-v2 cold,
construction, toolchain and carrier-producer gates of `select_carrier`. The
existing 127/128 entries and defaults are unchanged. Audit images cannot select
this normal route, and this entry cannot generate or rewrite a cold report.

## Actual order

1. Reopen the normal carrier, complete cold source map, seven-stage construction,
   full toolchain inventory, original carrier compile/pack outputs and owners.
   The projector HIA must belong to that same admitted source map and match its
   complete normal author's output.
2. Compile the projector with the selected cold B3 through original
   `compile_stage`/`release_compiler_calls`. Preserve the full compiler output,
   receipt and actual flat image. No experimental image is substituted.
3. Pass the entire supplied HIA text to the actual admitted toolchain executable
   `hia-seed-assembly --agent-compact`.
4. Apply complete Core, SSA, effects, resource, control-flow and all retained
   object-body/ABI rules to that actual Core and complete supplied partition.
5. Run the just-produced HIA projector on those actual inputs. Preserve the
   complete source, 16 MiB output scratch and 75,874,440-byte workspace. The
   returned HIANBP01 transport keeps its separate 8 MiB limit. The output tail
   contains decoder scratch and is not asserted to remain A5-filled.
6. Compare all actual request bytes with the complete hosted admission oracle,
   then frame the actual packet slices for the unchanged five-call carrier.
   Check full frontend/object/frontend/object/link returns, complete objects,
   relocation inventory and linked binding. Save ELF and descriptor as data.

The produced ELF is never executed. Every original phase terminal is retained
on failure. There is no retry or alternate production route. A later actual
successful invocation is required to establish this integrated order; previous
separate observations are not relabelled as one invocation.

## Exact domain

This particular carrier accepts two modules, public `f0` in module zero, and
the original `(readbuf, mutbuf, mutbuf) -> u32` ABI. It rejects other module
orders instead of reordering them. The underlying generic projection contract
retains its wider domain. Every original function, including unused functions,
must occur exactly once.

Per module, the original 128 definitions plus imports, 1,536 blocks and 8,192
ordinary operations remain. Per-function value, RDX call-budget and narrow
self-call rules are unchanged. The normal compiler helper keeps 20 seconds
and 1 MiB output/workspace. Each normal phase uses the original 30-second owner
and 3-second cleanup; the five-call carrier shares its original single owner.
No component limit or worker count is raised.

Whole-Core/body/ABI admission and file/process ownership are hosted. HIA performs
syntax, actual partition/interface serialization, component code generation,
object production and linking. Hosted request generation supplies comparison
data; only native packet slices feed the frontend. This does not claim that
the verifier or all orchestration has been rewritten in HIA.

## Invocation and prerequisites

Use absolute paths and a new output directory outside the source tree:

```sh
python3 -I -S -B tools/hia_native_budgeted_core_pipeline.py compile-source \
  --manifest /absolute/carrier/pipeline-manifest.json \
  --manifest-sha256 FULL_SHA256 \
  --source /absolute/program.hepta \
  --partition /absolute/whole-program.partition.json \
  --output /absolute/new-build
```

The carrier manifest comes from the existing normal builder. A complete current
native-v2 cold report must include `native_budgeted_core_projector.hepta`.
Adding it to Git alone does not register or qualify it: the actual normal source
authority/package writers, preparation, construction and cold chain must produce
their own new-source results. Historical 1919-source or audit results cannot
qualify this added source domain.

Reports explicitly retain hosted admission, no installed Worker qualification,
no COMPONENT_PRODUCTION/HIANAM assertion, no all-input compiler proof and no new
compiler fixed point. This explicit entry currently targets Linux x86-64 LP64.
