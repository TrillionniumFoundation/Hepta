"""Fixed immediate-v2 child owner; request data never selects its version."""
from . import hia_agent_leaf_execution as leaf
from .hia_agent_leaf_versions import LEAF_IMMEDIATES_V2 as VERSION

MODE = VERSION.mode
SUBJECT_SCHEMA = VERSION.subject_schema
INPUT_SCHEMA = VERSION.input_schema
REPORT_SCHEMA = VERSION.report_schema
SUBJECT_KEYS = leaf.SUBJECT_KEYS
HIGH_WORDS = leaf.HIGH_WORDS
ExecutionResultRejected = leaf.ExecutionResultRejected
source_identity = leaf.source_identity


def raw_subject(program, object_bytes, final_bytes):
    return leaf.raw_subject(program, object_bytes, final_bytes, delivery_profile=VERSION.delivery)


def admit_inputs(inputs, final_bytes, signatures):
    return leaf.admit_inputs(inputs, final_bytes, signatures, delivery_profile=VERSION.delivery)


def execute(request, final_bytes, *, memory_fd):
    return leaf.execute(request, final_bytes, memory_fd=memory_fd, delivery_profile=VERSION.delivery)


def check_report(report, inputs, object_bytes, final_bytes, program, cases, queries, *, deadline_met):
    return leaf.check_report(report, inputs, object_bytes, final_bytes, program, cases, queries,
        deadline_met=deadline_met, delivery_profile=VERSION.delivery)
