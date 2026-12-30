"""Verify one cumulative snapshot from a clean checkout of the experiments."""
from argparse import ArgumentParser
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
import runpy
import sys

SCRIPT = "339ba7ef993c31ded2a397b4e8fdcc914a4c7290d8c949f749523320b1d9cb83"
BATCHES = (
    ("hia_runtime_batch_text", "488a155fba35f48d4858465a9248ba6573222f6e6b3dddbf5e480e2107973466"),
    ("hia_runtime_data_forms", "073dffb368e26faefd010721e4e7338bf5e183df408d2ed29c59edee1ba74d09"),
    ("hia_runtime_vectors", "028ac461790fda78dd66bed444884c0094a1405be6885e64ef6875709e17de61"),
    ("hia_bellman_input", "34e5590ec6dc407895df7fe0aa8b1eb07d34665608f79d98f18aee1ae6e72409"),
    ("hia_runtime_memory_io", "6697b890683c16c29dd29ffc1d24504a157795a44384cb1c389dfeea5ca18944"),
    ("hia_runtime_multi_read", "3049413e53f3c2669725dc5c8aff9e3f560853210396e776b8718aa926b3e48f"),
    ("hia_runtime_view_frames", "0eb205815c042dc8e1d478e1ae327febb852b6424d2beaa21484de8820211372"),
    ("hia_runtime_render_schema", "99205e321be102cf5a8b453ad428960fabb7d230d8482cdd8fbde98859fdd4ac"),
    ("hia_runtime_profile_replay", "7b2c683bd2a596abf0fdedbbca822dae011a1579ac36bbaa8718f17cfb72eaa9"),
    ("hia_runtime_frame_families", "a0af08c1df6f42d037138bbd07daea11cd5f446f8cb022c9def0b626cbe5d589"),
    ("hia_runtime_record_streams", "2244ba941b04382144efdcfada18817a29ed3c4ff49316479e7fb41d296ef4f0"),
    ("hia_runtime_fields", "1a919470f0d78f57925d7765974154b53941dec13f8326ce7b14d61f656828d5"),
    ("hia_runtime_envelopes", "6babb8a9e637b1aaa8dcbb1e2775be9856d854294f2a62b6738799a826a3c40a"),
    ("hia_runtime_projections", "d4865d493b77f5802fb9c76602d61ea452a6da8d090a5805f71500d57cf11f51"),
    ("hia_runtime_window_replay", "e06f713498cbd12782ad9e94b7f9bd42b58078f023d3a4f78b1620ac0a0e19d4"),
    ("hia_runtime_data_chains", "4e82eecd0b5fd7223af35ebdb45796bca24125f659c0be78f05dbf66c7abf166"),
    ("hia_runtime_pure_catalog", "72f55ff01d594ddda5b4e4b0a424432c6fc3e0aa708943e33e9e1e0de9fe9aae"),
    ("hia_runtime_pure_frames", "8537f30dce1265019b197f3e0022e29b26288b18f488b7c94ff34c6a264f9540"),
    ("hia_runtime_typed_text", "d8fcfa066303916c800d199245fd981159f5a23a9011808d6bb57a81083fecf6"),
    ("hia_runtime_protocol_groups", "360b2ce7a10c7e6f20bcecde3da5443a81652c630d9d49c917b55af4ddcd2a4f"),
    ("hia_runtime_bundle_replay", "2e1ccb79e2fa1b172244431ab60d6f8b245f503d664ca919fdc093e3c994a2e3"),
    ("hia_runtime_lexical_metadata", "0abae1f09d58f3f4e90295c10518c3efac39d02ec22cbf5d2dc7ca9e5685814b"),
    ("hia_runtime_symbol_sets", "a211ec4ce5196eb4eee74d0b446cc70ffc6e9159d4626cb61b2d8aa9f3512f67"),
    ("hia_runtime_hex_frames", "5e5585e5c479d97b68389abeb536e45153e2bc32dad850e101013101e8e0a301"),
    ("hia_runtime_bundle_fields", "06c15e3f751732e2d8113e4ac7a4ce1b1112d922c4a2afaa5bd89aed98f5b195"),
    ("hia_runtime_body_envelope", "90e546053a4415ce22a58673150a94b03831196808eaacc1b6da9c3d18030d5b"),
    ("hia_runtime_binary_arrays", "1436138e477a14526b963c3367732d19f3c3575330846c93b8b7dcd2bf6ea20a"),
    ("hia_runtime_plan_envelope", "7969c6425e338d5bc05ff278862d5597510f021381d76e91d19bdd920f38119e"),
    ("hia_runtime_arithmetic", "b857bb7857328db0f631d39d0a2aa769525f10d46afb0628c4905f9673cc9adf"),
    ("hia_runtime_pure_text", "64f29335c9154aab03591d719940c5575db480143647cd8e055ab15e5e2dc5c9"),
    ("hia_runtime_edit_body", "d52a950f44e3458a825d12b8a0b847f526836ecefc376a76332a2ed3d189044a"),
)


def reproduce(ledger, root, last):
    business = root/'hia_runtime_business_examples'
    inputs = ['--ledger', ledger, '--base', business/'remaining.jsonl',
              '--business', business/'events.jsonl', '--text', root/'hia_runtime_text_entries/events.jsonl',
              '--array', root/'hia_runtime_array_entries/events.jsonl']
    for folder, stamp in BATCHES:
        inputs.extend(['--batch', stamp, root/folder/'events.jsonl'])
        if folder == last:
            break
    else:
        raise ValueError(last)

    tool = root/'hia_runtime_batch_text/receipt_ledger.py'
    if sha256(tool.read_bytes()).hexdigest() != SCRIPT:
        raise ValueError('ledger program')
    old = sys.argv
    try:
        sys.argv = [str(tool), *map(str, inputs)]
        data = StringIO()
        with redirect_stdout(data):
            runpy.run_path(str(tool), run_name='__main__')
    finally:
        sys.argv = old
    observed = data.getvalue().encode()
    if observed != (root/last/'remaining.jsonl').read_bytes():
        raise ValueError('remaining inventory')
    return len(observed.splitlines()), sha256(observed).hexdigest()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--ledger', type=Path, required=True)
    parser.add_argument('--experiments', type=Path, default=Path(__file__).resolve().parents[1])
    # The window experiment also records a standalone alternative branch.
    # Only its events enter the cumulative sequence after projections.
    choices = [p for p, _ in BATCHES if p != 'hia_runtime_window_replay']
    parser.add_argument('--through', choices=choices, default=choices[-1])
    args = parser.parse_args()
    count, digest = reproduce(args.ledger, args.experiments, args.through)
    print(args.through, count, digest)


if __name__ == '__main__':
    main()
