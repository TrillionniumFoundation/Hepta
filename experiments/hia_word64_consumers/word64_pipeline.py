# Derived by generate_word64_workspace.py; complete original checks retained.
"""Legacy experiment path for the package-owned word64 composition.

The original ordinary entry still constructs only its original pinned V5
owners. Shared functions/classes name the package in __module__; the legacy
module path and __file__ remain here. No installed admission is granted.
"""
from __future__ import annotations

from hepta.hia_word64_workspace_pipeline import (
    json, Path, struct, time,
    _render_assembly_document, ERRORS, arena_sizes, MAX_NODES,
    MAX_DEPTH, HIAProgramRejected, capture_workspace, bind_graph_result,
    digest, wire, WorkspaceRejected, LIMIT,
    LINK_LIMIT, LINK_WORKSPACE, TYPES, EFFECTS,
    CompilationRefused, save, expected_packet, _compile_with_owner_factory,
)
from experiments.hia_compiler_modules_v5_workspace.owned_native import OwnedFlatCompiler


def compile_in_owner(raw, entry, images, folder, transport, observations, events):
    """Called only inside the dedicated bounded owner, after source/owner admission."""
    return _compile_with_owner_factory(raw, entry, folder, transport, observations, events,
        lambda: {role: OwnedFlatCompiler(folder, role, image, observations) for role, image in images})
