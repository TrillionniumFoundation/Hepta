"""Generate the isolated, exact-parent compiler line-scan candidate."""
import json
from hashlib import sha256
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.hia_selfhost_line_scan import document, zero_byte_proof

ROOT = Path(__file__).resolve().parents[1]


def main():
    proof = zero_byte_proof()
    doc, names = document()
    output = ROOT / 'examples/hia_bootstrap/selfhost_line_scan.hepta'
    content = render_assembly(doc).encode()
    output.write_bytes(content)
    print(json.dumps({'bytes': len(content), 'sha256': sha256(content).hexdigest(),
        'functions': len(doc['functions']), 'target_function': names['discover_blocks'],
        'instructions': sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
        'blocks': sum(len(f['blocks']) for f in doc['functions']),
        'max_block_parameters': max(len(b['params']) for f in doc['functions'] for b in f['blocks']),
        'max_function_values': max(sum(len(b['params']) + sum(len(op['out']) for op in b['ops'])
            for b in f['blocks']) for f in doc['functions']),
        'word_predicate_proof': proof}, sort_keys=True))


if __name__ == '__main__':
    main()
