"""Publish the ordinary protocol-03 installation's native MCP entry.

The existing Worker entry is constructed first. These native DAG operations
copy authenticated release members, compare their whole digests and publish
explicit default/compatibility names. No host-language launcher is installed.
"""
from __future__ import annotations

import json

from tools.generate_hia_job_control_v1_release import EXTENSION, PRODUCTS, PROFILE
from tools.generate_hia_mcp_job_control_v1 import CONTRACT


# Release products and installed publications share the native owner's registry.
# An installed path must have its own name so publication cannot shadow the
# original release entry later imported for compatibility.
INSTALLED_DIRECTORY = "native-mcp"
DEFAULT_ENTRY = INSTALLED_DIRECTORY + "/hia-mcp-service"
COMPATIBILITY_ENTRY = INSTALLED_DIRECTORY + "/hia-mcp-service-legacy14"
INSTALLED_PROFILE = INSTALLED_DIRECTORY + "/" + PROFILE
INSTALLED_EXTENSION = INSTALLED_DIRECTORY + "/" + EXTENSION
INSTALLED_SELECTION = "native-mcp-profile.json"
INSTALLED_SCHEMA = "hepta.hia.installed-native-mcp-selection.v1"
INSTALLED_ARGUMENTS = ["runtime_config", "runtime_config_sha256",
                       "controller_manifest", "controller_manifest_sha256"]


def selection_fields():
    return {
        "schema": INSTALLED_SCHEMA,
        "worker_protocol": "03",
        "default_profile": CONTRACT,
        "default_executable": DEFAULT_ENTRY,
        "default_release_member": PRODUCTS["hia-mcp-service"],
        "default_public_tool_count": 16,
        "compatibility_executable": COMPATIBILITY_ENTRY,
        "compatibility_release_member": "hia-mcp-service",
        "compatibility_public_tool_count": 14,
        "source_profile": INSTALLED_PROFILE,
        "catalog_extension": INSTALLED_EXTENSION,
        "runtime_config": "runtime-config.json",
        "runtime_arguments": INSTALLED_ARGUMENTS,
        "controller_schema": "hepta.hia.mcp.controller.v26",
        "original_catalog_replaced": False,
    }


def selection_document(recipe, products):
    fixed = json.dumps(selection_fields(), sort_keys=True, separators=(",", ":")).encode("ascii")
    parts = [recipe.literal(fixed[:-1] + b',"files":{')]
    for index, (name, value) in enumerate(sorted(products.items())):
        prefix = (b"," if index else b"") + json.dumps(name).encode("ascii") + b':"'
        parts.extend((recipe.literal(prefix), recipe.hexdigest(value), recipe.literal(b'"')))
    parts.append(recipe.literal(b"}}\n"))
    return recipe.concat(*parts)


def publish_default_mcp(recipe):
    if recipe.protocol.number != "03":
        raise ValueError("versioned default MCP publication belongs only to Worker protocol 03")
    # The compatibility service has its own installed name. The new default
    # cannot overwrite or relabel the release's original fourteen-tool member.
    sources = {
        DEFAULT_ENTRY: PRODUCTS["hia-mcp-service"],
        COMPATIBILITY_ENTRY: "hia-mcp-service",
        INSTALLED_PROFILE: PROFILE,
        INSTALLED_EXTENSION: EXTENSION,
    }
    products = {}
    for name, source in sources.items():
        value = recipe.import_product(source)
        mode = 0o500 if name in (DEFAULT_ENTRY, COMPATIBILITY_ENTRY) else 0o400
        recipe.publish(name, value, mode, recipe.digest(value))
        products[name] = value
    descriptor = selection_document(recipe, products)
    recipe.publish(INSTALLED_SELECTION, descriptor, 0o400, recipe.digest(descriptor))
