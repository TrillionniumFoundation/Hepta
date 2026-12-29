"""Compare pinned standalone compilers consuming identical ordinary assembly sources."""
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import resource
from statistics import median
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
VARIANTS = ('control', 'emit', 'state')
ORDERS = tuple(permutations(VARIANTS))
INPUTS = ('selfhost', 'machine_encoding', 'assembly_renderer', 'core_json_frontend')


def digest(raw):
    return sha256(raw).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def pins(native):
    files = {}
    for line in (HERE / 'output.sha256').read_text().splitlines():
        expected, name = line.split()
        files[name] = (native / name).read_bytes()
        require(digest(files[name]) == expected, 'unexpected compiler input or image')
    return files


def cpu_ns():
    sample = resource.getrusage(resource.RUSAGE_CHILDREN)
    return round(1e9 * (sample.ru_utime + sample.ru_stime))


def timed(native, label, data):
    start = time.perf_counter_ns()
    cpu = cpu_ns()
    result = subprocess.run([str(native / (label + '.elf'))], cwd=native, input=data,
                            capture_output=True, timeout=30, env={'PATH': ''}, check=True)
    sample = [cpu_ns() - cpu, time.perf_counter_ns() - start]
    require(not result.stderr and result.stdout, 'unclean compiler output')
    return result.stdout, sample


def measure(native, cycles):
    require(1 <= cycles <= 10, 'cycles must be between one and ten')
    images = pins(native)
    inputs = {k: (Path('examples/hia_bootstrap') / (k + '.hepta')).read_bytes() for k in INPUTS}
    require(inputs['selfhost'] == images['control.hepta'], 'compiler source differs')
    expected = {}
    for key, data in inputs.items():
        for label in VARIANTS:
            result, _ = timed(native, label, data)
            require(expected.setdefault(key, result) == result, 'compiler warmup differs')
    require(expected['selfhost'] == images['control.flat'], 'original fixed point changed')
    samples = []
    for order in ORDERS * cycles:
        row = {}
        for label in order:
            row[label] = {}
            for key, data in inputs.items():
                result, row[label][key] = timed(native, label, data)
                require(result == expected[key], 'timed compilation differs')
        samples.append(row)
    require(pins(native) == images, 'compiler inputs changed')
    summary = {}
    for axis, clock in enumerate(('child_cpu', 'wall')):
        summary[clock] = {}
        for name, keys in (('selfhost', ['selfhost']), ('full_mix', INPUTS)):
            totals = {label: [sum(s[label][k][axis] for k in keys) for s in samples] for label in VARIANTS}
            summary[clock][name] = {}
            for label, times in totals.items():
                delta = [1 - actual / base for actual, base in zip(times, totals['control'])]
                summary[clock][name][label] = {
                    'median_ns': median(times), 'median_paired_saving_fraction': median(delta),
                    'faster_rounds': sum(d > 0 for d in delta)}
    return {'schema': 'hepta.hia.selfhost-emit-timings.v1', 'script_sha256': digest(Path(__file__).read_bytes()),
            'pins_sha256': digest((HERE / 'output.sha256').read_bytes()),
            'orders': ORDERS * cycles, 'samples_ns_child_cpu_wall': samples,
            'source_sha256': {k: digest(v) for k, v in inputs.items()},
            'flat_sha256': {k: digest(v) for k, v in expected.items()}, 'summary': summary}


if __name__ == '__main__':
    directory, cycles = sys.argv[1:]
    print(json.dumps(measure(Path(directory).resolve(strict=True), int(cycles)), indent=2, sort_keys=True))
