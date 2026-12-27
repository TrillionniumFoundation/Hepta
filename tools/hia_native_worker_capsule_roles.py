"""Ordered native Worker descriptor contracts for current-source recipe authoring.

The order remains the native capability ABI. These are declarations, not
images, receipts, runtime paths, or substitutes for admitted source bytes.
The migration preserves the reviewed native role graph while every execution
binds newly produced images and the complete current source inventory.
"""

READ_ROLES = (
    'hia-worker-admit', 'hia-worker-journal-call', 'hia-agent-worker-arguments',
    'hia-agent-mcp-input-schema', 'hia-agent-journal-read-workflow', 'hia-agent-journal',
    'hia-agent-read-carrier', 'hia-agent-store', 'hia-agent-store-ready',
    'hia-agent-read-effect', 'hia-agent-read-request', 'hia-agent-read-page', 'hia-worker-data',
    'hia-artifact', 'hia-agent-store-unique', 'hia-worker-response',
    'hia-agent-mcp-response-schema', 'hia-agent-journal-cost', 'hia-worker-terminal',
)

DESCRIBE_ROLES = (
    'hia-worker-admit', 'hia-worker-journal-call', 'hia-agent-worker-arguments',
    'hia-agent-mcp-input-schema', 'hia-agent-journal-read-workflow', 'hia-agent-journal',
    'hia-agent-read-carrier', 'hia-agent-store', 'hia-agent-store-ready',
    'hia-agent-discovery-effect', 'hia-agent-describe-request', 'hia-agent-discovery',
    'hia-agent-describe-bind', 'hia-artifact', 'hia-agent-store-unique',
    'hia-worker-response', 'hia-agent-mcp-response-schema', 'hia-agent-journal-cost',
    'hia-worker-terminal', 'hia-agent-discovery-carrier', 'hia-agent-discovery-artifact',
    'hia-agent-describe-answer',
)
BOOTSTRAP_ROLES = (
    'hia-agent-discovery-bootstrap-plan', 'hia-agent-discovery',
    'hia-agent-discovery-bootstrap-assemble', 'hia-agent-discovery-carrier',
    'hia-agent-store-init', 'hia-agent-store', 'hia-agent-store-ready', 'hia-agent-store-unique',
    'hia-artifact', 'hia-agent-discovery-artifact', 'hia-agent-discovery-effect',
)
DESCRIBE_OWNER = 'hia-agent-describe-worker-carrier'
BOOTSTRAP_OWNER = 'hia-agent-discovery-bootstrap-carrier'
ROLES = tuple(dict.fromkeys((*READ_ROLES, *DESCRIBE_ROLES, *BOOTSTRAP_ROLES, DESCRIBE_OWNER, BOOTSTRAP_OWNER)))
ARTIFACT_OWNER = 'hia-agent-artifact-worker-carrier'
ARTIFACT_ROLES = (
    'hia-worker-admit', 'hia-worker-journal-call', 'hia-agent-worker-arguments',
    'hia-agent-mcp-input-schema', 'hia-agent-artifact-journal', 'hia-agent-journal',
    'hia-agent-store', 'hia-agent-store-ready', 'hia-agent-store-unique',
    'hia-agent-journal-records', 'hia-agent-journal-observation', 'hia-agent-artifact-capture',
    'hia-agent-artifact-authority', 'hia-artifact', 'hia-agent-artifact-request',
    'hia-agent-input-carrier', 'hia-agent-discovery-artifact', 'hia-agent-discovery-effect',
    'hia-worker-response', 'hia-agent-mcp-response-schema', 'hia-agent-journal-cost',
    'hia-worker-terminal', 'hia-agent-artifact-diagnostic',
)
CONTEXT_OWNER = 'hia-agent-context-worker-carrier'
CONTEXT_ROLES = (
    'hia-worker-admit', 'hia-worker-journal-call', 'hia-agent-worker-arguments',
    'hia-agent-mcp-input-schema', 'hia-agent-context-journal', 'hia-agent-journal',
    'hia-agent-store', 'hia-agent-store-ready', 'hia-agent-store-unique',
    'hia-agent-context-journal-records', 'hia-agent-context-journal-observation',
    'hia-agent-artifact-capture', 'hia-agent-artifact-authority', 'hia-artifact',
    'hia-agent-context-request', 'hia-agent-discovery-carrier', 'hia-agent-discovery-artifact',
    'hia-agent-discovery-effect', 'hia-worker-response', 'hia-agent-mcp-response-schema',
    'hia-agent-journal-cost', 'hia-worker-terminal', 'hia-agent-context-diagnostic',
    'hia-agent-context-control-launcher', 'hia-agent-context-effect', 'hia-agent-context-store',
    'hia-agent-context-record', 'hia-agent-context-payload', 'hia-agent-context-workload',
    'hia-agent-context-cost', 'hia-nominal-constructor',
)
INSPECTION_OWNER = 'hia-agent-inspection-worker-carrier'
INSPECTION_ROLES = (
    'hia-worker-admit', 'hia-worker-journal-call', 'hia-agent-worker-arguments',
    'hia-agent-mcp-input-schema', 'hia-agent-inspection-journal', 'hia-agent-journal',
    'hia-agent-store', 'hia-agent-store-ready', 'hia-agent-store-unique',
    'hia-agent-inspection-journal-records', 'hia-agent-inspection-journal-observation',
    'hia-agent-artifact-capture', 'hia-agent-artifact-authority', 'hia-artifact',
    'hia-agent-context-request', 'hia-agent-discovery-carrier',
    'hia-agent-discovery-artifact', 'hia-agent-discovery-effect', 'hia-worker-response',
    'hia-agent-mcp-response-schema', 'hia-agent-journal-cost', 'hia-worker-terminal',
    'hia-agent-inspection-diagnostic', 'hia-agent-context-control-launcher',
    'hia-agent-context-effect', 'hia-agent-context-store', 'hia-agent-context-record',
    'hia-agent-context-payload', 'hia-agent-context-workload', 'hia-agent-context-cost',
    'hia-nominal-constructor', 'hia-agent-inspection-request', 'hia-agent-inspection-effect',
    'hia-agent-context-request', 'hia-agent-inspection-wire', 'hia-agent-worker-canonical',
    'hia-prepare-edit-query', 'hia-emit-object', 'hia-agent-inspection-lowering-elf',
    'hia-agent-inspection-lowering-frames',
)
CANDIDATE_OWNER = 'hia-agent-candidate-worker-carrier'
CANDIDATE_ROLES = (
    *(name.replace("inspection-", "candidate-") if name.startswith("hia-agent-inspection-") else name
      for name in INSPECTION_ROLES[:31]),
    'hia-agent-candidate-request', 'hia-agent-candidate-effect', 'hia-agent-context-request',
    'hia-import-assembly', 'hia-patch-result', 'hia-agent-candidate-json-ingress',
    'hia-agent-candidate-admission-diagnostic',
    'hia-typed-workspace', 'hia-typed-workspace.json',
    'hia-typed-workspace-nominal.json', 'hia-agent-candidate-typed',
)
ROLLBACK_OWNER = 'hia-agent-rollback-worker-carrier'
ROLLBACK_ROLES = (
    *(name.replace('inspection-', 'rollback-') if name.startswith('hia-agent-inspection-') else name
      for name in INSPECTION_ROLES[:31]),
    'hia-agent-worker-rollback', 'hia-agent-native-artifact-metadata',
    'hia-agent-context-request', 'hia-agent-borrowed-export-wire',
)
EMIT_OWNER = 'hia-agent-emit-worker-carrier'
EMIT_ROLES = (
    *(name.replace('inspection-', 'emit-') if name.startswith('hia-agent-inspection-') else name
      for name in INSPECTION_ROLES[:31]),
    'hia-agent-emit-request', 'hia-agent-native-artifact-metadata', 'hia-agent-context-request',
    'hia-agent-emit-effect', 'hia-agent-emit-receipt', 'hia-agent-emit-build-observation',
    'hia-agent-worker-profile-bindings', 'hia-agent-candidate-request', 'hia-build-object',
    'hia-agent-borrowed-export-wire', 'hia-agent-retained-build', 'hia-agent-publication-observation',
    'hia-agent-worker-build-custody', 'hia-agent-emit-verification', 'hia-agent-worker-proof-scope',
    'hia-agent-worker-block-layout', 'hia-emit-object', 'hia-agent-inspection-lowering-elf',
    'hia-agent-inspection-lowering-frames', 'hia-agent-worker-canonical', 'hia-agent-worker-object-inventory',
    'hia-elf-link-direct-shared', 'hia-build-object', 'hia-agent-worker-borrowed-build-report',
    'hia-worker-scalar-implementation', 'hia-agent-worker-register-layout',
    'hia-agent-worker-finite-observation', 'hia-agent-worker-finite-reference', 'hia-reference-wire',
    'hia-agent-worker-finite-domain', 'hia-agent-worker-finite-batch', 'hia-agent-worker-finite-transcript',
    'hia-agent-worker-machine-replay', 'hia-safe-core-prove', 'hia-agent-worker-compositional-skeleton',
    'hia-agent-worker-compositional-replay', 'hia-agent-worker-compositional-barrier', 'hia-proof-cnf',
)
PROOF_TRUST_MAGIC = b'HIAPTK02'
PROOF_TRUST_NATIVE_OFFSET = 224
PROOF_TRUST_NATIVE_BYTES = 135
PROOF_TRUST_BYTES = PROOF_TRUST_NATIVE_OFFSET + PROOF_TRUST_NATIVE_BYTES
PROOF_TRUST_CHECKERS = ('hia-nominal-constructor', 'hia-agent-worker-verify-evidence')
PROOF_TRUST_RUNTIME_MAX = 128
ADOPT_OWNER = 'hia-agent-adopt-worker-carrier'
ADOPT_ROLES = (
    *(name.replace('emit-', 'adopt-') if name in (
        'hia-agent-emit-journal', 'hia-agent-emit-journal-records', 'hia-agent-emit-journal-observation',
        'hia-agent-emit-diagnostic',
    ) else name for name in EMIT_ROLES),
    'hia-agent-worker-adopt-claims', 'hia-agent-worker-adopt-authority', 'hia-agent-worker-rollback',
)
VERIFY_OWNER = 'hia-agent-verify-worker-carrier'
VERIFY_ROLES = (
    *(name.replace('emit-journal', 'verify-journal') if name.startswith('hia-agent-emit-journal')
      else 'hia-agent-mcp-proof-schema' if name == 'hia-agent-mcp-response-schema'
      else name for name in EMIT_ROLES),
    'hia-agent-worker-verify-request', 'hia-agent-worker-verify-evidence',
    'hia-agent-worker-verify-finding', 'hia-agent-worker-verify-documents',
    'hia-agent-worker-verify-receipt', 'hia-agent-worker-verify-replay',
    'hia-agent-worker-verify-machine-finding',
)
NATIVE_ROLES = tuple(dict.fromkeys((*ROLES, *ARTIFACT_ROLES, ARTIFACT_OWNER,
                                  *CONTEXT_ROLES, CONTEXT_OWNER,
                                  *INSPECTION_ROLES, INSPECTION_OWNER, *CANDIDATE_ROLES, CANDIDATE_OWNER,
                                  *ROLLBACK_ROLES, ROLLBACK_OWNER, *EMIT_ROLES, EMIT_OWNER,
                                  *ADOPT_ROLES, ADOPT_OWNER, *PROOF_TRUST_CHECKERS,
                                  *VERIFY_ROLES, VERIFY_OWNER)))

REPLAY_ACTORS = (
    ('ADMIT', 'hia-worker-admit'), ('PROJECT', 'hia-worker-journal-call'),
    ('FLOW', 'hia-agent-evaluate-journal'), ('JOURNAL', 'hia-agent-journal'),
    ('STORE', 'hia-agent-store'), ('READY', 'hia-agent-store-ready'),
    ('UNIQUE', 'hia-agent-store-unique'), ('RECORD', 'hia-agent-evaluate-journal-records'),
    ('OBSERVE', 'hia-agent-evaluate-journal-observation'), ('TERMINAL', 'hia-worker-terminal'),
)

INTAKE_ACTORS = (*REPLAY_ACTORS,
         ('ARGUMENT', 'hia-agent-worker-arguments'), ('INPUT_SCHEMA', 'hia-agent-mcp-input-schema'),
         ('PLAN', 'hia-agent-worker-evaluate-request'), ('CONTEXT', 'hia-agent-context-request'),
         ('CONTEXT_STORE', 'hia-agent-context-store'), ('PROFILE', 'hia-agent-artifact-authority'),
         ('PUBLISHER', 'hia-artifact'), ('BINDING', 'hia-agent-worker-evaluate-input-binding'),
         ('NOMINAL', 'hia-nominal-constructor'), ('REFERENCE_BATCH', 'hia-evaluate-reference-batch'),
         ('PROJECTOR', 'hia-evaluate-projector'), ('OWNED', 'hia-owned-reference-wire'))

DOCUMENT_ROLES = ('hia-agent-store', 'hia-agent-store-ready', 'hia-agent-store-unique', 'hia-artifact',
         'hia-agent-discovery-artifact', 'hia-agent-publication-observation', 'hia-agent-native-artifact-metadata')

UNKEYED_ACTORS = (
    ('ADMIT', 'hia-worker-admit'), ('PROJECT', 'hia-worker-journal-call'),
    ('FLOW', 'hia-agent-evaluate-journal'), ('JOURNAL', 'hia-agent-journal'),
    ('ARGUMENT', 'hia-agent-worker-arguments'), ('INPUT_SCHEMA', 'hia-agent-mcp-input-schema'),
    ('DIAGNOSTIC', 'hia-agent-evaluate-diagnostic'), ('COMPOSE', 'hia-worker-response'),
    ('COST', 'hia-agent-journal-cost'), ('STORE', 'hia-agent-store'),
    ('READY', 'hia-agent-store-ready'), ('UNIQUE', 'hia-agent-store-unique'),
    ('TERMINAL', 'hia-worker-terminal'),
)

REPLAY_OWNER = "hia-agent-evaluate-replay-worker-carrier"
INTAKE_OWNER = "hia-agent-evaluate-intake-worker-carrier"


def evaluate_route(*, intake=False):
    if intake:
        return INTAKE_OWNER, "--worker-evaluate-intake", tuple(name for _, name in INTAKE_ACTORS)
    return REPLAY_OWNER, "--worker-evaluate-replay", tuple(name for _, name in REPLAY_ACTORS)


def replay_inventory(*, intake=False):
    owner, _, roles = evaluate_route(intake=intake)
    return tuple(dict.fromkeys((*NATIVE_ROLES, *roles, owner)))

RUN_INPUT = 'hia-agent-evaluate-run-input-worker-carrier'
PROOF = 'hia-agent-evaluate-proof-worker-carrier'
PLANNER = 'hia-evaluate-run-plan'
RUNNER = 'hia-agent-evaluate-run-worker-carrier'
REPORT = 'hia-evaluate-report-flow'
LEDGER = 'hia-evaluate-cost-ledger-flow'
UNKEYED = 'hia-agent-evaluate-unkeyed-worker-carrier'
UNKEYED_ROLES = tuple(name for _, name in UNKEYED_ACTORS)
CLOSEOUT = 'hia-agent-evaluate-closeout-worker-carrier'
PAID_ROLES = ('hia-agent-store', 'hia-execution-budget-session', 'hia-evaluate-budget-observation',
              'hia-evaluate-budget-store', 'hia-evaluate-paired-batch', 'hia-direct-call')
REPORT_ROLES = ('hia-owned-reference-wire', 'hia-direct-call', 'hia-evaluate-reference-report',
                'hia-evaluate-native-report', 'hia-evaluate-settlement', 'hia-evaluate-measurements')
LEDGER_ROLES = ('hia-evaluate-cost-ledger', 'hia-agent-store', 'hia-artifact')
CLOSE_ROLES = (*DOCUMENT_ROLES, 'hia-evaluate-publication', 'hia-evaluate-settlement', 'hia-agent-journal-cost')
PROOF_ROLES = (*ADOPT_ROLES, 'hia-agent-worker-evaluate-request')


def public_route():
    _, mode, roles = evaluate_route(intake=True)
    return RUN_INPUT, mode, roles


def inventory():
    replay, _, replay_roles = evaluate_route()
    return tuple(dict.fromkeys((*NATIVE_ROLES, *public_route()[2], RUN_INPUT, *PROOF_ROLES, PROOF, PLANNER,
                                *PAID_ROLES, RUNNER, *REPORT_ROLES, REPORT, *LEDGER_ROLES, LEDGER,
                                *CLOSE_ROLES, CLOSEOUT, *replay_roles, replay, *UNKEYED_ROLES, UNKEYED)))

BOOTSTRAP_FILES = (
    ('assembly_grammar', 'HIA_AGENT_ASSEMBLY.md'),
    ('core_language', 'HIA_PROGRAM.md'),
    ('machine_plan_guide', 'HIA_AGENT_MACHINE_PLANS.md'),
    ('proof_contract_guide', 'HIA_AGENT_PROOF_RESULTS.md'),
    ('machine_validation_guide', 'HIA_SAFE_CORE_MACHINE_VALIDATION.md'),
    ('buffer_lifecycle_guide', 'HIA_AGENT_BUFFER_LIFECYCLE.md'),
    ('macro_policy_guide', 'HIA_AGENT_MACRO_POLICY.md'),
    ('byte_bootstrap_guide', 'HIA_DIRECT_BYTE_BOOTSTRAP.md'),
    ('self_hosting_core_guide', 'HIA_SELF_HOSTING_CORE.md'),
    ('self_hosting_core_support', 'HIA_SELFHOST_CORE_SUPPORT.json'),
    ('tool_catalog', 'HIA_AGENT_NATIVE_TOOL_CATALOG.json'),
)

KINDS = ("read", "readonly", "native", "evaluate-replay", "evaluate-intake", "evaluate-full")
CAPSULE_ROLES = {
    "read": READ_ROLES,
    "readonly": ROLES,
    "native": NATIVE_ROLES,
    "evaluate-replay": replay_inventory(),
    "evaluate-intake": replay_inventory(intake=True),
    "evaluate-full": inventory(),
}


def checked_roles(kind):
    if type(kind) is not str or kind not in CAPSULE_ROLES:
        raise ValueError("unknown native Worker capsule kind")
    roles = CAPSULE_ROLES[kind]
    if (not 1 <= len(roles) <= 384 or len(roles) != len(set(roles))
            or any(type(name) is not str or not name.startswith("hia-")
                   or len(name.encode("ascii")) > 127 or "/" in name
                   for name in roles)):
        raise ValueError("native Worker ordered role domain differs")
    return roles
