"""Author HIA Worker and Agent manifest roles with stable historical wire tags."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_machine_build import manifest_source, unit

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/worker_build.hepta'
LEGACY_OWNERS = ('worker_report', 'json_wire', 'execution_budget', 'slot_ledger', 'slot_result',
                 'retirement_state', 'agent_data_json', 'agent_identity', 'agent_binary64', 'agent_binary64_format')
OWNERS = LEGACY_OWNERS + ('owned_lease_transition',)


def templates():
    for name in LEGACY_OWNERS:
        protocol = name.replace('_', '-')
        yield name, unit(protocol, protocol)
    yield 'bundle', (b'{\n  "policy_manifest": "policy/manifest.json",\n  "policy_manifest_sha256": "',
                     b'",\n  "schema": "hepta.hia.worker-report-bundle.v1",\n  "wire_manifest": "wire/manifest.json",\n  "wire_manifest_sha256": "',
                     b'"\n}\n')
    # Append new roles after the existing bundle (tag 139), never inside it.
    yield 'owned_lease_transition', unit('owned-lease-transition', 'owned-lease-transition')


def generate():
    return render_assembly(document(manifest_source(list(templates()), 129), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
