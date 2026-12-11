# Ordinary complete native nominal admission — 2026-12-11

## Change and actual scope

Ordinary `verify_program` now admits a detached composite v1–v4 input through
its selected complete HIA nominal program, or the existing matching-source
package owner when one is available. That executable performs both nominal
lowering and complete primitive Core admission in a fresh process. The host
checks the returned canonical representation and constructs the ordinary
`VerifiedProgram`; it does not call the retained elaborator or primitive
semantic checker a second time in this selected path.

A portable checkout, explicit empty reference selection, an explicitly
selected component domain, and an active Worker retain their existing
admission domains. Once a complete program is selected, a selection,
execution, or diagnostic failure propagates without a reference semantic
fallback. Explicit request admission retains its existing owner. Native host
requirements apply only after an optional package owner actually exists.

The complete executable has its own observation record. It is never encoded
as a flat mmap helper. The observer captures the actual sealed executable
file descriptor before the process runs, checks its bytes and seals, retains
the real selection and its complete input snapshots, and independently
re-reads those inputs at the terminal boundary after owner callbacks.
The recorded identity includes the executable, selection, compiler, cold
record where present, source inventory, and selection origin. A record grants
no execution authority and claims no machine-checked semantic refinement.

The verified-input and current-checker scopes now subscribe to these actual
program observations. Five scalar proof entries also keep an exception-safe
observation scope through their existing finalization: translation, scalar
calls, bounded translation, scalar totality, and scalar call totality. The
original profile/refusal bodies remain intact. New program fields appear
only after a complete program was actually observed; existing mmap records
retain their exact shape. The strict existing SafeCore report reader is
unchanged, so this observation does not expand a primitive-only proof domain.
Scalar finalization includes the terminal program check in its existing wall
time deadline when that entry declares one. Current-source and loaded-source
inventories include the new adapter and observation code.

## Exact production surface

- `hepta/hia_program.py`
- `hepta/hia_nominal_program_native.py`
- `hepta/hia_nominal_program_observation.py`
- `hepta/hia_core_admission_sources.py`
- `hepta/hia_verified_input_identity.py`
- `hepta/hia_current_checker_identity.py`
- `hepta/hia_scalar_proof_contract.py`
- `hepta/hia_translation_validation.py`
- `hepta/hia_scalar_call_validation.py`
- `hepta/hia_bounded_unroll.py`
- `hepta/hia_scalar_totality.py`

This component does not change any HIA compiler source, package pin, public
support-contract completion flag, native build limit, or old proof reader.
The accompanying whole-selfhost code audit distinguishes the narrow retained
selfhost compiler domain from the existing full Core, module, and ELF owners.

## Actual controls

The source controls passed 13 tests covering portable/reference behavior,
component and Worker ownership, primitive input selection, failure
propagation, ordinary scope lifetime, nested scopes, and exception cleanup.
The native qualifier passed 56 ordinary calls: seven valid composite cases,
four public input forms, and two routes. All returned the same canonical
original and Core bytes as the retained reference. The seven cases cover
stored loans, generic enum owners, cooperative tasks, recursive chains,
partial record roundtrips, partial chains, and returned field loans.
The four forms are dict, canonical bytes, formatted JSON text, and fresh
reverification of an existing `VerifiedProgram`.

The explicit route uses the actual source-bound development program. The
package-dispatch probe changes only the package factory to return that same
independently admitted real program. The process and its returned semantic
bytes are real. This probe does **not** validate wheel RECORD, an installed
package, or a matching-source cold build. The 56 calls ran with failure
sentinels for both retained semantic implementations and recorded zero calls
to either.

A separate unmodified-function run exercised seven provenance consumers and
nine more actual native admissions: verified input, current checker, and all
five scalar proof entries. It checked the exact fresh executable/source
records, kept the original proof outcomes and profiles, and confirmed scope
cleanup. These ordinary resource examples remain outside the respective
scalar proof profiles; their `unknown` results are not called proofs.
Together the current-source qualifier records **65 actual native admissions**.

The real complete program was produced by 26 compile receipts: 22 semantic
components and four transport/embed templates, followed by the existing HIA
static linker. It is 6,365,897 bytes, SHA256
`9b944c56b8ce692931456e94980c2344e3effdda242d1268460ecd400f150251`.
The retained current compiler is 646,696 bytes, SHA256
`cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`.
The construction report is DEVELOPMENT_ONLY. The qualifier rechecks every
current construction source before reusing those real build outputs and
performs a final unchanged-input check. No cold/native release claim follows.

## Remaining integration boundaries

This is a verified component checkpoint. The old optimizer family has
additional reports that use their own `checker_sha256` and nested proof
composition. A following component must carry the same actual-program
observation through the complete legacy optimization / guarded / narrowing /
reduction / leaf-expansion / resource-contract call chain before the default
integration is described as closing every proof-consumer provenance path.
Static inclusion of adapter filenames alone does not satisfy that boundary.

Root integration must freeze the complete resulting production/support set
and rebuild the actual downstream package/native qualification from those
exact inputs. Previous root 162/465-input observations do not qualify these
changed Python paths. `whole_HIA_language_self_hosted`, whole-native delivery,
installed-package qualification, and matching-source cold qualification all
remain false in this component report.

Evidence: `docs/evidence/hia-nominal-default-admission-20261211/` contains the
current native report, actual development build record, and source-test log.
