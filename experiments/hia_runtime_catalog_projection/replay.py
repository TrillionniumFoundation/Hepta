"""Pinned two-width catalog projection and direct typed data handoffs."""
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SUPPORT = HERE.parent/'hia_runtime_layout_projection'
for path, expected in (
    (SUPPORT/'static_batch.py', '7efba90bbef7e41384b72ef28ddd9d4013f47ec6cfc41e90b55eef8d71f3e3f2'),
    (HERE/'catalog_math.py', '706154f74b63c95d1d2cf309d664953abbbe4471cfb3633985495003b36215fa'),
):
    if sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(path.name)
sys.path[:0] = [str(HERE), str(SUPPORT)]
from static_batch import Batch, restore
from catalog import need
import catalog_math


class BoundDriver:
    """Carry only the measured bytes of each preceding, already checked f0."""

    def __init__(self, driver, records):
        self.driver, self.layouts = driver, {}
        self.children = {r['label']: r['recipe']['child'] for r in records if r['role'] != 'dependency'}
        self.sent = 0

    def run(self, i, label, packet, out, work, role):
        if role != 'dependency':
            child = self.layouts[self.children[label]]
            need(packet.endswith(child), ('typed input', label))
            packet = packet[:-len(child)]+child
            self.sent += 1
        result = self.driver.run(i, label, packet, out, work, role)
        if role == 'dependency':
            n, value = result[:2]
            need(i in catalog_math.SUPPORT and 0 < n <= len(value), label)
            self.layouts[label] = bytes(value[:n])
        return result


class Catalog(Batch):
    def compare(self, data, driver=None):
        if driver is None:
            tables = {}
            for r in data:
                recipe = r['recipe']
                if r['role'] == 'dependency':
                    output = restore(r['data'], r['size'][1])
                    tables[r['label']] = output[:r['result']]
                else:
                    recipe['raw'] += tables[recipe['child']].hex()
            need(len(tables) == 6, 'catalog count')
            return super().compare(data)
        bound = BoundDriver(driver, data)
        super().compare(data, bound)
        need(bound.sent == 16 and len(bound.layouts) == 6, 'typed transfers')


suite = Catalog(HERE, catalog_math,
                portable='901f849c7ccdf06eeefeda584ead5b5984dd95a7dd1c3103932dfbdf972e3285',
                script='03e5f7aee2f9e3120b7123ac357fda65bee9fd80c40cdf0af62f7b5184a4c887',
                before='706d2387ddd82e61d62eabda3087212be1d6b481cddd4fc77b2241b0e4f48c37',
                after='ec396a84724448c432e9a0b5b2b079914abe2f903f821a92a6f0d7d070c99763',
                counts=dict(positive=8, dependency=6, control=4, reject=4),
                steps=7451822, compared=980316,
                previous=('text', 'public', 'state', 'archive', 'wire', 'numeric',
                          'segment', 'frame', 'record', 'layout'))

if __name__ == '__main__':
    suite.main()
