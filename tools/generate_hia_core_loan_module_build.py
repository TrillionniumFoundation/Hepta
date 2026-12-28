"""Author the fixed-shape HIA HCL1 object and linker manifest command."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_machine_build import manifest_source, unit

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/core_loan_module_build.hepta'
ROLES = ('core-loan-module-object', 'core-loan-module-linker')


def generate():
    source = manifest_source([(name, unit(name, name)) for name in ROLES], 145)
    return render_assembly(document(source, 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
