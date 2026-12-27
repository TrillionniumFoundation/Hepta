# Capacity v97 generation qualification

This development checkout binds M0 and all three M3 profiles to capacity v97.
Use the original v95 checkout and matching runtime for a v95 deployment.
A v95 or v96 receipt cannot qualify a v97 build. Build the fresh M0 with
`experiments/hia_compiler_modules_v9_worker/capacity_v97/build.py`.
All three generational worker names contain `capacity-v97-generational`.
Preserve the original checkout, file identities and full captures throughout
the run. Previous observations are historical and do not qualify this tree.

# Current-source complete v9 module compiler generations

This opt-in development profile runs M0 -> M1 -> M2 -> M3 using the complete
compiler subject. Its generation schema is v2 and is distinct from the
historical 3ec experiment. Old 3ec observations are not accepted as current
source evidence.

Freeze and commit the candidate source first. Build a fresh M0 with the original
v9 installation builder in that exact checkout and original absolute source
root. Invoke this driver from the same checkout, supplying both the exact
current HEAD and that actual M0 manifest SHA256. The driver requires a clean
ordinary checkout and binds the complete source closure and its own three
implementation files. It never changes an original M0 receipt or rewrites a
generation stage.

The fixed protocol has 19 process-owned stages and 175 actual native calls:
72 candidate compiler calls, 72 independent reference calls, 30 native module
owner calls, and one deliberate post-return SIGTERM control. It builds all
four fresh owners at every transition, uses those actual owners for the full
four-module construction, then executes the new module compiler and its actual
flat successors on full source and error/recovery controls. Reference output
is never a candidate product. All original guarded output/workspace bytes and
physical identities are reconciled after ECHILD before candidate publication.

The original controller budget is 180 seconds plus 3 seconds cleanup. Each
native stage uses wall20/CPU10/AS256MiB/stack8MiB/cleanup3. Classic and slot
buffers retain the 1MiB bound. Graph and frontend allocations use the original
count/arena formulas; object output/workspace are 1MiB; linker output is 8MiB
and workspace is 16MiB. Every actual role capacity is retained in the report.

Use explicit absolute canonical source paths and a fresh output directory
outside the source checkout. Relative baseline roots, symlink aliases,
noncanonical roots and output inside a source tree are rejected before mkdir.
Run this driver isolated, no-site, without bytecode writes or inherited HEPTA_/HIA_ selectors.

Command shape:

    /usr/bin/python3 -I -S -B experiments/hia_compiler_modules_v9_generations/run.py \
      --baseline-root /absolute/original/frozen-checkout \
      --expected-baseline-head EXACT_FROZEN_HEAD \
      --module-manifest /absolute/fresh-m0/installation-files/module-manifest.json \
      --module-manifest-sha256 EXACT_FRESH_M0_MANIFEST_SHA256 \
      --output /absolute/new/generations

This driver produces generation evidence, not an installed JSON compiler.
The separate generation installation builder must validate the unmodified full
lineage, execute the original 16-call M3 installation sequence, reconcile all
outputs after ECHILD and atomically publish its distinct development manifest.

The original ModuleV9Selection and default worker remain unchanged. An explicit
generation producer continues to emit objects only. Installed compiler execution
does not authorize execution of arbitrary worker outputs, and the separately
generated complete-compiler.o still has no public f0 resource export.

Retain every failed run. Cumulative execution counts include only native stages
whose original backing buffers were reconciled; later HOLD does not erase
earlier confirmed execution. Whole-chain PASS and installation admission are
separate decisions. The interruption product is never admitted.


## Explicit M3 development installation

The builder selects the original M0 manifest without rewriting it. It validates
the exact 19-stage order, every complete predecessor admission, original source
HEAD/root and implementation closure. Equal M2/M3 machine bytes do not make
their admissions interchangeable. It checks the original product inode pins
and rereads every original guarded output/workspace both before and after the
new installation stage. Published record copies explicitly do not restore that
physical custody.

The installation uses the original 16-call sequence: six reference/module
packer compilations, one native bridge pack, eight slot/bridge comparisons,
and one native CLI pack. The controls retain a 16-byte output and a LIMIT-minus-
one workspace. The actual bridge remains 99 bytes. The original installation
helper executes every call; an optional observer records actual monotonic
invocation intervals for this new profile. Default callers keep their original
observation fields. All 10 module-construction rows and all 16 installation rows
must lie within their own original owner request's start/deadline window.

    /usr/bin/python3 -I -S -B experiments/hia_compiler_modules_v9_generations/build_installation.py \
      --generation-root /absolute/new/generations \
      --expected-generation-inputs-sha256 EXACT_INPUTS_SHA256 \
      --expected-generation-result-sha256 EXACT_RESULT_SHA256 \
      --module-manifest /absolute/fresh-m0/installation-files/module-manifest.json \
      --module-manifest-sha256 EXACT_FRESH_M0_MANIFEST_SHA256 \
      --expected-head EXACT_FROZEN_HEAD \
      --output /absolute/new/m3-installation

Run the same command first with a different fresh output directory and
--interrupt-after-native for the actual 16-call post-return SIGTERM control.
That run must retain HOLD and ECHILD evidence without a selectable manifest.
A fresh normal run then demonstrates recovery; partial files are never reused.

After all checks, the builder writes a private staging directory and atomically
renames it to installation-files. Only that completed parent name is accepted
by ModuleV9GenerationSelection. The paired compiler manifest stores the
executable basename, so the rename does not alter its executable binding. A
failed final readback retires the directory under an unselectable name.

The new manifest schema is
hepta.audit.current-v9-capacity-v97-generation-worker-installation.v1; its leaf is
module-generation-manifest.json. The only new administrator worker profile is
module-built-classic-v9-capacity-v97-generational-object-development-v1. It uses the normal
selfhost manifest/pin flags. No public tool argument may select it.

The ordinary-worker observer keeps the original full compiler object case,
native encoding re-emission, fresh worker replay, f0 resource-export refusal,
shared/execution/adoption/rollback/slot refusals, 45-second process budget and
original frozen context deadlines:

Use an isolated configured Python environment with jsonschema available for
this host observer. It checks its interpreter mode and Draft202012Validator
dependency before creating observer output or dispatching any Worker call.
The generation driver and native installation retain their no-site process
protocol.

    /absolute/observer-venv/bin/python -I -B experiments/hia_compiler_modules_v9_generations/run_worker_qualification.py \
      --manifest /absolute/new/m3-installation/installation-files/module-generation-manifest.json \
      --manifest-sha256 EXACT_M3_MANIFEST_SHA256 \
      --output /absolute/new/m3-worker-observation

These commands do not install a native Core composition or grant Rust MCP/SSH
a new profile. A generational native Core composition requires a separate real
build and admission. The emitted worker complete-compiler.o remains an
object-only subject with zero target invocations; it is not the installed M3
compiler executed by this experiment.
