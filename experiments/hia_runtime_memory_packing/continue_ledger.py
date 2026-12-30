"""Extend the pinned cumulative ledger from edit_body through the seven memory packing cases."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import importlib.util
import json
from types import SimpleNamespace

PRIOR = '6b598120f1868e46665831538b21c98cd735631fa8f45b486d573850c1402e36'
ADDED = (
    ('hia_runtime_line_projection', '6e351e5da3f8724325b50f11df68fa28c89c9f39dd843e5a3ba480b69f37751f'),
    ('hia_runtime_byte_views', '195223a0cc72af9ea3885ac82c4c957e3d02f97c2aeeb85af93120cdad494528'),
    ('hia_runtime_batch_body', '2c79df5e0854de3f9bc1ef5e6ceee34f74b7d271ded23395298379f61402526f'),
    ('hia_runtime_protocol_frames', 'f5fbc792b210cd31d28da2274289530769a7274798ae70cbf3149179bb739fdb'),
    ('hia_runtime_label_sources', '3f90cb6667d9564ea6d49458bb3899b9bf600a6822c115581b79e5eefa9ba8ce'),
    ('hia_runtime_composed_arrays', '9f187ad87d0df5502a4de3774276a992e925c12e9b6d6b24d041eebd4b9d4c49'),
    ('hia_runtime_further_arrays', '9226e74998bb953dc90c25544c0b39504405028f4a53d4766c74a02a1083e674'),
    ('hia_runtime_memory_tree', '7f53cd5690e895993ad3b220fbe95563a59d89e20ac14dd294e06bdb82eb1473'),
    ('hia_runtime_document_arrays', '3be189f7fa66ee8ef0f274da8f8e397bccd0f1fe26532749bfef1982d06ea708'),
    ('hia_runtime_large_arrays', '884e3d4c6022be596cecbed507d84fe9581c2eda4c40b7c84b29767ac3bea72d'),
    ('hia_runtime_large_formats', '285460387ce393701a8c744574948bafd59aadc8486d93268a64ca6659a6630c'),
    ('hia_runtime_regex_arrays', '8b77f3ab76d18b69db0598b206c0ceff3147789735cb7038478013c4847bb345'),
    ('hia_runtime_large_catalog', 'fb05d37b2a16852f6cf11f5b8b69eb0de239b748850e8c71cbab6cb0bf304686'),
    ('hia_runtime_memory_packing', '90f7af39f3a6ce8ed81a7bf76fd53f0ebf6bea22b545ff0a66672af0bde915e8'),
)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--ledger', type=Path, required=True)
    parser.add_argument('--experiments', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    root = args.experiments
    path = root/'hia_runtime_edit_body/cumulative.py'
    if sha256(path.read_bytes()).hexdigest() != PRIOR:
        raise ValueError('previous ledger script')
    spec = importlib.util.spec_from_file_location('prior', path)
    prior = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prior)
    prior.BATCHES += ADDED
    for folder, _ in ADDED[12:]:
        count, stamp = prior.reproduce(args.ledger, root, folder)
        print(folder, count, stamp)

    # Verify the combined paths, content deduplication and exclusion counts too.
    script = root/'hia_runtime_batch_text/receipt_ledger.py'
    if sha256(script.read_bytes()).hexdigest() != prior.SCRIPT:
        raise ValueError('ledger program')
    spec = importlib.util.spec_from_file_location('receipt_ledger', script)
    ledger = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ledger)
    business = root/'hia_runtime_business_examples'
    options = SimpleNamespace(ledger=args.ledger, base=business/'remaining.jsonl',
                              business=business/'events.jsonl',
                              text=root/'hia_runtime_text_entries/events.jsonl',
                              array=root/'hia_runtime_array_entries/events.jsonl',
                              batch=[(h, root/name/'events.jsonl') for name, h in prior.BATCHES])
    facts, gap = ledger.cumulative(options)
    body = (json.dumps(facts, sort_keys=True, indent=2)+'\n').encode()
    here = root/ADDED[-1][0]
    if body != (here/'inventory.json').read_bytes() or ledger.encode(gap) != (here/'remaining.jsonl').read_bytes():
        raise ValueError('cumulative report')


if __name__ == '__main__':
    main()
