# HIA Agent dual-borrow Q32 verification

The explicit dual-borrow profile connects the independent supplied-ELF checker
to the Agent verification and retained-evidence paths. It supports one
acyclic primitive-v9 export with readbuf, mutbuf -> u32, four raw ABI words
and an exact maximum extent of 88 bytes.

## Selection and authority

Construct a fresh service with:

```python
HIAAgentService(new_state_root, artifact_roots=(artifact_directory,),
                dual_q32_proof=True)
```

The Boolean defaults to False. The service issues validation_dual_q32 only
for this explicit selection. It rejects simultaneous selection of the
existing selfhost, hosted ARM, typed-workspace, complete-pipeline and
scalar-call execution producers. The ordinary validation profile retains
its original behavior.

Request the issued validation_dual_q32 reference with one
lowering_refinement claim, a native_artifact subject and no base program.
The service profile is
hia.agent.safe-core.dual-borrow-q32-supplied-elf.x86_64.v1.
The checker method is
independent_dual_borrow_q32_supplied_elf_validation.

Proof production and consumption preserve the original context, objective,
cost, build, evaluation, adoption and lease gates. This proof capability
grants no execution authority. The selected profile participates in request
binding and in the complete installed-source identity recheck.

## Evidence chain

The route obtains the actual retained Core, object, final ELF and build
receipt through the existing service store. It applies the exact dual
source gate and invokes the independent checker with the remaining
original context budget, capped by the checker's existing 60000 ms limit.

All five ordered obligations are required:

1. Caller-contract satisfiability.
2. Machine memory-access bounds.
3. SysV stack alignment and preservation.
4. Terminal outcome coverage.
5. Core-to-final-image return, abort and caller-byte relation.

The two loans share one arbitrary caller-byte array. Raw invalid ABI
tuples, including aliases rejected by the ordered guards, remain in the
domain. The model observes writes that occurred before an abort.

Every complete SMT query and its original .smt2.result.json companion are
retained as separate typed artifacts with exact byte identities. The dual
six-field query record is separate from the existing scalar query format.
Consumption rechecks the full result row as well as both artifact hashes.

The consumer checks the selected method/profile/schema, no-baseline native
subject, exact input/Core/object/final identities, extent manifest,
current checker closure and pinned solver, all ordered obligations,
query identities, status, claims and deadline. A refutation requires its
actual ABI-word/RSP/model witness.

Retained verification rereads original Core/object/final bytes, reapplies
the source gate and ELF binder, checks original query/result bytes and
reconstructs the scoped conclusion. Journal replay uses those retained
bytes and requires the original selected installation identity; it does
not issue a second solver run.

Deadline checks cover completion of the proof consumer, evidence
publication, retained consumption and replay publication. A late positive
solver result cannot establish a proved Agent response. These are the
method's final authority checks; external response transport is outside
the Python clock check.

## Closed wire registration

The catalog contains the new checker method once in each of the three
hia_verify output enum projections. The generator adds that same single
member to PROOF_CHECKER. The enum remains closed. The existing historical
tool-object check removes exactly the new member from those projections
before comparing its unchanged historical digest.

The actual regenerated schema report is
docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json. It binds the current
catalog and generator, records jsonschema 4.25.1, and reports 366 fixture
checks for 12 tools and 24 schemas. Its stated scope is wire/schema
validation.

## Actual validation

Root executed the following on the fixed 17a source plus the preceding
dual-memory/arithmetic/source/ELF increments. Python was 3.14.4 and Z3 was
the repository-pinned 4.15.4.0 distribution. jsonschema 4.25.1 was installed
in the isolated verification environment.

| Run | Actual result |
| --- | --- |
| Contract generator | exit 0; 366 checks; generated catalog exactly equals proposed bytes |
| Original Stage 5 r2 suite | 11 methods; 10 ok lines and one subtest error; exit 1 |
| Corrected Agent suite | 12 methods passed; unittest 2.999 s |
| Existing historical tool-object check | one method passed; unittest 0.120 s |

The original failure was a test-layer error: a core subject combined with
lowering_refinement is rejected by the closed client schema before a
server call. The corrected test separately requires that exact
ValidationError and zero callback dispatch. The service-scope control
uses an issued canonical_lowering/backend/lowering subject and requires
E_HIA_PROOF_SCOPE. The other three scope controls require that same
explicit server error. Production code and wire gates were unchanged by
this test correction.

The successful suite builds one tiny copy artifact, performs two real
five-obligation validations, and checks retained evidence, cross-profile
refusal, fourteen metadata/obligation changes, companion-file changes,
actual artifact-byte changes, late publication/consumption/replay, and
selected-service restart. Its generated-function execution entry is
guarded against invocation throughout. Twelve method passes are not
twelve model-quality or native-owner passes.

Actual H process identifiers:
- Initial generator/suite: 1a2a6906a91-d253-18995.
- Corrected suite/history: 1a2a696a896-d253-18a59.

The corrected suite leaves all supplied production sources and the
58-file raw checker closure unchanged. Full logs and original failure
artifacts are retained under the heptatrader research branch, in
research/weight_space_programming/wsp_research_5177/offline_continuation_v384/resumed_v388/v453_hia_dual/.

## Fixed recursive NDU kernel result

The unchanged recursive_step.hia, blob
7a27853a14c1a8f739f6095026f8148e6b2221f1, was independently assembled and
linked from a clean source tree exactly equal to the published
833078863d65b6e24bccc490340bc90576cac743 tree.

Its one raw validation attempt retained the original 60000 ms deadline
and returned E_HIA_SAFE_CORE_MACHINE: machine path budget exceeded at the
existing 4096-state bound. The outer run took 9.195 seconds. Core, object,
final ELF, complete checker source and exception are preserved. It
produced no completed SMT obligation set and requested no kernel
invocation.

This is a path-enumeration limit, not a semantic counterexample. The fixed
NDU artifact and a new native owner remain unqualified. The old installed
owner keeps its original workload-schema refusal with zero native calls
and zero leases. Its private configuration and journal have not been
reinterpreted under this profile.

## Reproduction commands

```text
python -B tools/generate_hia_agent_native_contract.py
python -B -m unittest tests.test_hia_agent_dual_q32_proof -v
python -B -m unittest tests.test_hia_agent_slot_status.SlotStatusSourceTests.test_original_tool_objects_and_private_ordinal_are_preserved -v
```

Set HIA_DUAL_Q32_AGENT_EVIDENCE to a new directory to preserve isolated
tool observations. Use a fresh bytecode-cache namespace when binding a
source checkout. The independent Core/x86/ELF models, pinned solver and
explicit live-allocation/loader assumptions remain part of the proof's
scope; recursive global utility and model quality require their own
measurements.
