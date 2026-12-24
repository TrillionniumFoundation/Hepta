"""Read-only source API discovery for explicit independently checked plans.

These are intentionally distinct from the live build/backend catalog. Source
availability is not an installed MCP route, supported target runtime or proof
receipt. No candidate generation, host selection or execution occurs here.
"""
from hashlib import sha256
import json

SCHEMA = "hepta.hia.selected-machine-plan-source-profiles.v1"
U64_MAX = (1 << 64) - 1


def _rows():
    from . import hia_x64_constant_division_plan as xdiv
    from . import hia_x64_constant_division_v2_plan as xdiv2
    from . import hia_arm64_constant_division_plan as armdiv
    from . import hia_x64_scaled_affine_validation as affine
    from . import hia_x64_acyclic_branch_validation as branch
    from .hia_arm64_constant_division_validation import TARGETS
    from .hia_x64_scalar_leaf_module_validation import MAX_EXPORTS, MAX_ENTRY_BYTES, MAX_INSTRUCTIONS

    common = ["schema", "core_sha256", "function", "divisor"]
    division_scope = {
        "core_schema": "hepta.hia.program.v8", "functions": 1,
        "input": ["u64"], "output": ["u64"], "effects": ["trap"],
        "shape": "one literal u64 divisor and one checked quotient returned",
        "divisor": {"minimum": 2, "maximum": U64_MAX},
    }
    def row(profile, plan, build, check, targets, selectors, fields, bound, scope):
        return {"profile": profile, "plan_schema": plan,
                "source_api": {"build": build, "validate": check, "required_keywords": selectors,
                               "validate_required_keywords": ["target"] if "target" in selectors else []},
                "targets": targets, "exact_plan_shapes": fields, "max_plan_bytes": bound,
                "source_scope": scope, "independent_supplied_byte_proof_required": True,
                "publication_mode": "create-only after independent proof",
                "installed_mcp_route": False, "production_activated": False,
                "execution_authorized": False, "whole_isa_proved": False,
                "descriptor_is_admission": False}
    yield row(xdiv.PROFILE, xdiv.PLAN_SCHEMA, "build_x64_constant_division_object",
              "validate_x64_constant_division_object", ["x86_64-unknown-linux-gnu"],
              ["machine_plan"],[{"keys": common+["magic","shift"]}],4096,division_scope)
    yield row(xdiv2.PROFILE, xdiv2.PLAN_SCHEMA, "build_x64_constant_division_v2_object",
              "validate_x64_constant_division_v2_object", ["x86_64-unknown-linux-gnu"],
              ["machine_plan"],[{"variant":"power_shift","keys":common+["variant","shift"]},
                                {"variant":"mulhi_add_shift","keys":common+["variant","shift","magic"]}],4096,division_scope)
    yield row(armdiv.PROFILE, armdiv.PLAN_SCHEMA, "build_arm64_constant_division_object",
              "validate_arm64_constant_division_object", sorted(TARGETS),["target","machine_plan"],
              [{"keys":common+["target","magic","shift"]}],4096,division_scope)
    yield row(affine.PROFILE, affine.SCHEMA, "build_x64_scaled_affine_object",
              "validate_x64_scaled_affine_object", ["x86_64-unknown-linux-gnu"], ["machine_plan"],
              [{"keys":["schema","core_sha256","functions"]}],65536,
              {"core_schema":"hepta.hia.program.v8", "max_functions":MAX_EXPORTS,
               "input_types":["u64"],"output":["u64"],"effects":[],
               "max_machine_instructions_per_leaf":MAX_INSTRUCTIONS,
               "max_entry_bytes":MAX_ENTRY_BYTES,"shape":"closed register-only scalar operations, wrapping arithmetic"})
    yield row(branch.SCHEMA, branch.SCHEMA,
              "build_x64_acyclic_branch_object", "validate_x64_acyclic_branch_object",
              ["x86_64-unknown-linux-gnu"], ["machine_plan"],
              [{"keys":["schema","core_sha256","instructions"]}],65536,
              {"core_schema":"hepta.hia.program.v8","functions":1,"input":["u64","u64"],
               "output":["u64"],"effects":[],"max_source_blocks":8,"max_machine_instructions":64,
               "shape":"closed unsigned acyclic CFG; exact forward rel8/CMOV predicates"})


def selected_machine_plan_source_profiles():
    """Detached, canonicalizable guidance. Existing installed catalog is unchanged."""
    rows = sorted(_rows(), key=lambda v: v["plan_schema"])
    data = {"schema":SCHEMA,"profiles":rows,"source_tree_only":True,
            "selection_is_explicit":True,"adds_installed_tools":False,
            "coverage":"five explicit source API families only; ordinary and hosted build catalog separate",
            "default_build_profiles_changed":False,"production_activated":False}
    # Round-trip also prevents mutable shared descriptor rows within one return.
    raw = json.dumps(data, sort_keys=True, separators=(",",":"), allow_nan=False).encode()
    detached = json.loads(raw)
    return {"catalog":detached,"catalog_sha256":sha256(raw).hexdigest()}
