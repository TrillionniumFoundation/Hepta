"""Private, compile-only HIA service for an already reviewed Pair8 package.

This service has no network or tool registration. It uses the ordinary Agent
journal, candidate admission, emit and verify methods. A distinct installation
identity prevents its artifacts from becoming ordinary runtime inputs.
"""
from __future__ import annotations

from pathlib import Path
import tempfile

from . import hia_pair8 as producer
from .hia_agent_contract import installation_manifest
from .hia_agent_service import HIAAgentService
from .hia_agent_store import digest, reject, wire
from .hia_pair8_checked import _producer_identity, _prove_supplied
from .hia_pair8_native_proof import DOMAIN, METHOD, SERVICE, require, validation_profile
from .hia_pair8_package import _exclusive, _sha, _wire
from .hia_pair8_release import _match_behavior
from .hia_safe_core import PAIR8_ARTIFACT_PROFILE
from .hia_safe_core_leaf_elf import PAIR8_LAYOUT


class Pair8BuildService(HIAAgentService):
    """An exclusive one-package owner. No general-purpose service or execution API."""
    def __init__(self, state, document, approval, linker, timeout_ms=15000):
        _exclusive()
        self.document = document
        self.approval = approval
        self.linker = linker
        self.timeout_ms = timeout_ms
        self.seal = self._selection()
        super().__init__(state)

    def _selection(self):
        return dict(profile=SERVICE, package_sha256=_sha(_wire(self.document)),
                    worker_evidence_sha256=digest(self.approval), linker_sha256=self.linker,
                    producer_sha256=_producer_identity())

    def _current_installation(self):
        _exclusive()
        ordinary = installation_manifest()
        require(ordinary == self.approval["installation"] and self._selection() == self.seal
                and self.seal["package_sha256"] == self.approval["package_sha256"],
                "original Pair8 selection or implementation changed")
        return dict(ordinary, backend_sha256=digest(dict(ordinary=ordinary, selection=self.seal)))

    def _profiles(self):
        # No generic discovery, execution, machine-plan or slot profile is installed.
        self.profiles, self.profile_artifacts = {}, {}
        for role in ("compiler", "backend", "target", "lowering", "artifact", "validation"):
            body = dict(schema="hepta.hia.pair8.static-profile.v1", role=role,
                        implementation=self.identities, selection=self.seal,
                        target="x86_64-unknown-linux-gnu", output_kind="shared",
                        inline_utf8_only=True, execution_authority=False, deployment_authority=False)
            if role == "validation":
                body = validation_profile(self.identities)
            name = "validate" if role == "validation" else role
            ref, item = self.store.profile("hia-pair8-"+name+"-v1", body)
            self.profiles[role], self.profile_artifacts[role] = ref, item

    def _journal_request_binding(self, tool, arguments):
        return dict(super()._journal_request_binding(tool, arguments),
                    pair8_static_backend=self.identities["backend_sha256"])

    def call(self, tool, arguments):
        if tool not in {"hia_artifact", "hia_context", "hia_candidate", "hia_verify", "hia_emit"}:
            reject("E_HIA_PAIR8_STATIC", "only the static build sequence is available")
        if tool == "hia_artifact":
            require(arguments["source"]["kind"] == "utf8", "only original inline inputs are admitted")
        if tool == "hia_candidate":
            source = arguments["change"]
            require(source["kind"] == "import" and source["format"] == "core-json"
                    and self.store.get(source["source"], kind="input")[0].hex() in
                        (self.document["subjects"]["base"], self.document["subjects"]["candidate"]),
                    "only the reviewed Core inputs are admitted")
        require(self._current_installation() == self.identities, "static service identity changed")
        return super().call(tool, arguments)

    def _blocked(self, *args, **kwargs):
        reject("E_HIA_PAIR8_STATIC", "this proof service cannot execute or modify a slot")

    _hia_evaluate = _hia_adopt = _hia_rollback = _blocked
    acquire_slot = invoke_lease = release_slot = _blocked

    def _original_program(self, ref, name, context):
        raw, owner = self.store.get(ref, kind="core")
        require(raw.hex() == self.document["subjects"][name] and owner == dict(context=context),
                "different reviewed Core or context")

    def _hia_verify(self, args):
        self._original_program(args["candidate"], "candidate", args["context"])
        if args["subject"] == {"kind":"core"}:
            self._original_program(args["base_program"], "base", args["context"])
            require(args["claims"] == ["core_admission", "behavior_equivalence"], "both original Core claims required")
        else:
            require(args["subject"]["kind"] == "native_artifact" and args["base_program"] is None
                    and args["claims"] == ["lowering_refinement"], "one exact native refinement required")
        result = super()._hia_verify(args)
        require(all(c["status"] == "proved" and c["execution_authority_granted"] is False
                    and c["global_safety_proved"] is False for c in result["checks"]), "unproved Pair8 claim")
        self._budget(self._context(args["context"]))
        return result

    def _core_receipt(self, refs, context, candidate):
        ref, = refs
        record, _ = self.store.get_json(ref, kind="verification-receipt")
        require(record["subject"] == {"kind":"core"} and record["validation_profile"] == self.profiles["validation"]
                and [c["claim"] for c in record["checks"]] == ["core_admission","behavior_equivalence"]
                and all(c["status"] == "proved" for c in record["checks"]), "wrong Core proof for emission")
        self._original_program(record["base_program"], "base", context)
        self._original_program(candidate, "candidate", context)
        self._verification(ref, context, candidate)
        check = record["checks"][1]
        proof, _ = self.store.get_json(check["evidence_artifact"], kind="verification-evidence")
        _match_behavior(check, proof, self.document)

    def _hia_emit(self, args):
        require(args["output_kind"] == "shared" and args["codegen"] == dict(kind="canonical",
                lowering_profile=self.profiles["lowering"]), "only the reviewed static Pair8 image is available")
        self._core_receipt(args["verification_receipts"], args["context"], args["candidate"])
        result = super()._hia_emit(args)
        self._build_inputs(result["build_receipt"], args["context"], result["native_artifact"])
        self._budget(self._context(args["context"]))
        return result

    def _build_record(self, program, obj_ref):
        proof = self.document["proof"]
        return dict(schema="hepta.hia.pair8.native-build.v1", selection=self.seal, kind="shared",
            implementation_sha256=self.identities["backend_sha256"], machine_plan_sha256=None,
            core_sha256=program.sha256, input_sha256=program.input_sha256, foreign_buffer_exports=[],
            artifact_sha256=self.document["subject_sha256"]["image"], object_artifact=obj_ref,
            object_sha256=self.document["subject_sha256"]["object"], text_sha256=proof["text_sha256"],
            entry_symbol=proof["entry_symbol"], request=proof["request"], encoder_source_sha256=producer.ENCODER_SHA256,
            encoder="bounded-hia-core-vm", object_writer="hosted", linker="GNU ld", execution_observed=False)

    def _compile(self, program, kind, machine_plan, timeout_ms, *, foreign_buffer_exports=()):
        require(kind == "shared" and machine_plan is None and not foreign_buffer_exports and timeout_ms > 0
                and program.canonical_bytes.hex() == self.document["subjects"]["candidate"],
                "unsupported Pair8 build profile")
        result = producer.build_pair8(program, timeout_seconds=min(60, timeout_ms/1000),
                                      expected_linker_sha256=self.linker)
        original, proof = self.document["subjects"], self.document["proof"]
        require(type(result) is producer.Pair8Build and type(result.object_bytes) is type(result.final_bytes) is bytes
                and result.object_bytes.hex() == original["object"] and result.final_bytes.hex() == original["image"]
                and result.core_sha256 == program.sha256 and result.input_sha256 == program.input_sha256
                and result.linker_sha256 == self.linker and result.encoder_source_sha256 == producer.ENCODER_SHA256
                and result.export == proof["entry_symbol"] and list(result.request) == proof["request"]
                and _sha(result.text_bytes) == proof["text_sha256"], "new emission differs from the original package")
        obj = self.store.put(result.object_bytes, "build-object", dict(schema="hepta.hia.agent.build-object.v1",
            core_sha256=program.sha256, machine_plan_sha256=None, installation=self.identities))
        return result.final_bytes, self._build_record(program, obj)

    def _validate_native_build(self, record, data, metadata, program):
        obj = super()._validate_native_build(record, data, metadata, program)
        excluded = {"schema", "native_artifact", "native_build", "backend_profile", "target_profile", "verification_receipts"}
        require(wire(metadata) == wire({k:v for k,v in record.items() if k not in excluded})
                and wire(record["native_build"]) == wire(self._build_record(program, record["object_artifact"]))
                and record["machine_plan"] is None and record["codegen"] == dict(kind="canonical",
                    lowering_profile=self.profiles["lowering"]) and record["output_kind"] == "shared"
                and obj.hex() == self.document["subjects"]["object"] and data.hex() == self.document["subjects"]["image"]
                and "execution_profile" not in record and "execution_subject" not in record, "changed build evidence")
        self._core_receipt(record["verification_receipts"], record["context"], record["candidate"])
        return obj

    def _prove_originals(self, subject, context, program, retained=None):
        built, image, obj, checked = self._build_inputs(subject["build_receipt"], context, subject["native_artifact"])
        require(checked.canonical_bytes == program.canonical_bytes, "different native candidate")
        selected = self.document["proof"]
        binding = self._native_refinement_binding(subject, built, checked, obj, image)
        binding.update(artifact_layout=PAIR8_LAYOUT, selection=self.seal)
        with tempfile.TemporaryDirectory(prefix="hia-pair8-proof-") as directory:
            queries = Path(directory)/"queries"
            budget = min(self.timeout_ms, self._remaining_ms(self._context(context)))
            report, request, literal = _prove_supplied(program, obj, image, budget, queries)
            require(list(request) == selected["request"] and _sha(literal) == selected["text_sha256"]
                    and report["solver"] == selected["solver"]
                    and _sha(_wire(report["source_identity"])) == selected["machine_sources_sha256"],
                    "fresh machine proof differs from package")
            refs = []
            for i, (row, original) in enumerate(zip(report["obligations"], selected["machine_queries"], strict=True)):
                name = f"{i:02}-{row['name']}.smt2"
                require(name == row["query_file"], "unexpected query filename")
                data = (queries/name).read_bytes()
                require(original == dict(name=row["name"], result=row["result"], query_sha256=_sha(data),
                        smt2=data.decode()) and row["query_sha256"] == _sha(data), "different machine query")
                if retained is None:
                    ref = self.store.put(data, "machine-validation-query")
                else:
                    ref = retained[i]["artifact"]
                    require(self.store.get(ref, kind="machine-validation-query")[0] == data,
                            "retained query differs from fresh proof")
                refs.append(dict(name=name, sha256=_sha(data), artifact=ref))
        self._budget(self._context(context))
        # Local wall observations are outside the portable proof identity.
        report.pop("elapsed_seconds")
        for row in report["obligations"]:
            row.pop("elapsed_seconds")
            row.pop("solver_timeout_ms")
        return dict(method=METHOD, service_profile=SERVICE, profile=PAIR8_ARTIFACT_PROFILE, outcome="proved",
                    artifact_binding=binding, validation=report, source_identity=report["source_identity"],
                    checker_sha256=digest(report["source_identity"]), solver=report["solver"], queries=refs,
                    deadline_met=True)

    def _independent_native_refinement(self, args, program, context, **unused):
        return "proved", DOMAIN, self._prove_originals(args["subject"], args["context"], program)

    def _check_native_refinement_evidence(self, evidence, subject, context, program, *, scalar_calls=False):
        require(not scalar_calls and evidence.get("method") == METHOD, "wrong native checker")
        self._check_machine_queries(evidence["queries"], evidence["validation"])
        actual = self._prove_originals(subject, context, program, retained=evidence["queries"])
        require(wire(actual) == wire({k:v for k,v in evidence.items() if k != "proof_binding"}),
                "different retained native evidence or machine queries")
