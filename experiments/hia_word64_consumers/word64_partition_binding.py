# Derived by generate_word64_workspace.py; complete original checks retained.
"""Complete immutable source partition binding for the word64 profile."""
import json

def bind_partition(workspace_raw, facts_raw, namespace, parts):
    """Bind the parent's complete-source partition without re-verifying HIA text.

    The parent derives both byte strings from the captured complete source before
    it freezes the child request. Whole Core, exact budgets, graph/call identity,
    frontend bytes and object output are still admitted inside the original
    bounded native owner by the unchanged workspace pipeline.
    """
    from experiments.hia_compiler_owners_modular.owner_partition import require, digest, counts
    from .word64_workspace_protocol import wire
    workspace, facts = json.loads(workspace_raw), json.loads(facts_raw)
    require(facts["schema"] == "hepta.audit.explicit-consumer-partition.v1"
            and facts["namespace"] == namespace and facts["parts"] == parts
            and facts["original_function_bodies_changed"] is False
            and facts["unreachable_functions_removed"] is False
            and facts["native_graph_executed"] is False
            and facts["automatic_default_partitioning_added"] is False,
            "explicit complete-source partition scope differs")
    require(workspace["schema"] == "hepta.hia.core-workspace.v1"
            and len(workspace["modules"]) == parts, "complete module inventory differs")
    functions, owners = [], {}
    for index, module in enumerate(workspace["modules"]):
        require(module["core"]["schema"] in {"hepta.hia.program.v8", "hepta.hia.program.v9"}
                and module["core"]["schema"] == workspace["modules"][0]["core"]["schema"]
                and module["core"]["module"] == namespace + "_part_" + str(index),
                "selected consumer module identity differs")
        for function in module["core"]["functions"]:
            name = function["name"]
            require(name not in owners, "consumer function duplicated")
            owners[name] = index
            functions.append(function)
    require(counts(functions) == facts["counts"]
            and {f["name"]: digest(wire(f)) for f in functions} == facts["body_sha256"],
            "consumer function body/count binding differs")
    members = [name for component in facts["SCCs"] for name in component]
    require(len(members) == len(owners) and set(members) == set(owners)
            and all(component and len({owners[name] for name in component}) == 1
                    for component in facts["SCCs"]),
            "consumer SCC omitted, duplicated or split")
    return facts


def partition(raw, namespace, parts):
    from hepta.hia_agent_assembly import assemble_program
    from .word64_consumer_partition import partition_document
    from .word64_workspace_protocol import wire
    core = assemble_program(raw).as_dict()
    workspace, facts = partition_document(core, namespace=namespace, parts=parts)
    return wire(workspace), wire(facts)
