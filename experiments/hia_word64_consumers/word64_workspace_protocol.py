# Derived by generate_word64_workspace.py; complete original checks retained.
"""Legacy experiment path for the package-owned word64 protocol.

All original names refer to the same package objects. This module selects no
native owner and grants no installed or MCP admission. Function and class
__module__ names the package; this adapter keeps the experiment __file__.
"""
from __future__ import annotations

from hepta.hia_word64_workspace_protocol import (
    deepcopy, dataclass, sha256, json,
    re, struct, encode_workspace, RESULT,
    NONE, verify_program, PROFILE, INPUT_SCHEMA,
    CORE_SCHEMAS, MAX_WORKSPACE_BYTES, MAX_MODULES, MAX_FUNCTION_RECORDS,
    MAX_IMPORTS, MAX_EXPORTS, MAX_BLOCKS, MAX_OPERATIONS,
    MAX_FUNCTION_BLOCKS, MAX_PARAMETERS, MAX_FUNCTION_SSA, TYPES,
    EFFECTS, IDENT, PUBLIC_IDENT, WorkspaceRejected,
    require, wire, digest, name,
    parameters, function_budget, WorkspaceCapture, ModuleInput,
    WorkspacePlan, capture_workspace, bind_graph_result,
)
