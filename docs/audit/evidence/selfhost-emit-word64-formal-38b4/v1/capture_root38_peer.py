"""Freeze the requested small Root peer attachment without copying its large graph."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parent
SOURCE = Path('/tmp/hia-root-recovery-38b4-001')


def pin(path):
    data = path.read_bytes()
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()}


def main():
    graph_path = SOURCE / 'PROOF38_ROOT_PEER.json'
    graph_pin = pin(graph_path)
    graph = json.loads(graph_path.read_bytes())
    result_path = SOURCE / 'PROOF38_ROOT_COMPLETE_READBACK.json'
    result = json.loads(result_path.read_bytes())
    assert graph['passed'] and result['passed']
    assert graph['complete_before_after_inputs'] == 145 and graph['complete_before_after_bytes'] == 54048517
    assert graph['inputs_before'] == graph['inputs_after']
    assert graph['new_lean_hia_or_native_calls'] == 0
    assert result['commit'] == '574999215deed3d82f443867ae2c92f00e2c7346'
    assert result['printed_theorem_records'] == 38 and result['new_failed_attempts'] == 5
    assert graph['complete_public_original_readback_result']['sha256'] == pin(result_path)['sha256']
    files = ['PROOF38_ROOT_COMPLETE_READBACK.json', 'run_proof38_root_readback.py',
             'proof38_public_reader_root.py', 'proof38-root-attempt001/run_proof38_root_readback.py',
             'proof38-root-attempt001/proof38_public_reader_root.py', 'proof38-root-attempt001/FAILURE.json']
    before = {name: pin(SOURCE / name) for name in files}
    out = ROOT / 'root38-peer'
    out.mkdir(mode=0o700, exist_ok=False)
    for name in files:
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SOURCE / name, target)
        assert pin(target) == before[name]
    after = {name: pin(SOURCE / name) for name in files}
    assert before == after and pin(graph_path) == graph_pin
    summary = {'schema': 'hepta.root38-compact-peer-attachment.v1', 'passed': True,
               'reviewed_commit': result['commit'], 'reviewed_tree': result['tree'],
               'root_peer_full_record': {'original_local_path': str(graph_path), **graph_pin},
               'root_complete_readback': before['PROOF38_ROOT_COMPLETE_READBACK.json'],
               'input_count': 145, 'input_bytes': 54048517,
               'original_graph_before_after_equal': True, 'full_graph_copied': False,
               'root_peer_elapsed_ns': graph['elapsed_ns'],
               'reader_failure_retained': graph['prior_data_reader_failure_retained'],
               'complete_tree_identity_bound': graph['resolved_tree_bound_by_exact_commit_and_full_merkle_recomputation'],
               'working_copy_before_historical_call_independently_observed': False,
               'copied_files': before, 'copied_files_after': after,
               'new_lean_hia_native_calls': 0,
               'scope': 'Exact compact attachment; the unchanged 145-input physical graph stays at its original local path.'}
    (out / 'ROOT38_PEER_SUMMARY.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'passed': True, 'files': len(files), 'full_graph_copied': False,
                      'root_peer_full_record': graph_pin, 'complete_result': summary['root_complete_readback']}))


if __name__ == '__main__':
    main()
