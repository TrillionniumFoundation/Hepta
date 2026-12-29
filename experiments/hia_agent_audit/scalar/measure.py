"""Execute trusted, previously checked local files on Linux x86-64."""
from pathlib import Path
from hashlib import sha256
from statistics import median
import itertools
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile

def measure(caller, images, expected):
    if platform.machine() != 'x86_64' or platform.system() != 'Linux':
        raise ValueError('Linux x86-64 required')
    rust = shutil.which('rustc') or str(Path.home()/'.cargo/bin/rustc')
    cpp = shutil.which('g++')
    if not cpp:
        raise RuntimeError('g++ required')
    def digest(data):
        return sha256(data).hexdigest()
    with tempfile.TemporaryDirectory(prefix='hia-compare-') as work:
        area = Path(work)
        def run(*cmd):
            return subprocess.check_output(cmd, cwd=work, timeout=40, text=True)
        for name in ('original', 'candidate'):
            if digest(images[name]) != expected[name]:
                raise ValueError('image mismatch')
            (area / (name+'.so')).write_bytes(images[name])
        (area / 'caller.cpp').write_text(caller)
        (area / 'rust.rs').write_text('''#![no_std]
#[no_mangle]
pub extern "C" fn adjust(x:u64)->u64 { ((x ^ 90) as u8).wrapping_add(46) as u64 }
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! { loop {} }
''')
        (area / 'cpp.cpp').write_text('''#include <cstdint>
extern "C" std::uint64_t adjust(std::uint64_t x) {
    return static_cast<std::uint8_t>((x ^ 90u) + 46u);
}
''')
        run(rust,'--edition=2021','--crate-type=cdylib','-C','opt-level=3','-C','target-cpu=native',
            '-C','panic=abort','-C','lto=fat','rust.rs','-o','rust.so')
        run(cpp,'-std=c++17','-O3','-march=native','-flto','-shared','-fPIC','cpp.cpp','-o','cpp.so')
        run(cpp,'-std=c++17','-O3','-march=native','caller.cpp','-ldl','-o','caller')
        cpu = min(os.sched_getaffinity(0))
        result = run('taskset','-c',str(cpu),'./caller')
        rows = [list(map(int,line.split())) for line in result.splitlines()]
        expected_cells = list(itertools.product(range(2),range(24),range(4)))
        if sorted(tuple(row[:3]) for row in rows)!=expected_cells or any(len(x)!=4 or x[-1]<=0 for x in rows):
            raise ValueError('incomplete timing data')
        times = {(d,r,k):t for d,r,k,t in rows}
        summary = []
        for dist in range(2):
            samples = [[times[dist,r,k] for r in range(24)] for k in range(4)]
            summary.append({'ns_per_call':[median(x)/1048576 for x in samples],
                            'candidate_over_each':[median(a/b for a,b in zip(samples[1],other))
                                                   for other in samples],
                            'candidate_faster_pairs':[sum(a<b for a,b in zip(samples[1],other))
                                                      for other in samples]})
        model = next((line.split(':',1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines()
                      if line.startswith('model name')),None)
        return {'cpu':model,'logical_cpu':cpu,'rustc':run(rust,'--version').strip(),
                'g++':run(cpp,'--version').splitlines()[0],'inputs_per_library':512,
                'routes':['original','candidate','rust','cpp'],'distributions':['permuted','mostly_zero'],
                'calls_per_sample':1048576,'warmup_rounds':4,'paired_rounds':24,'summary':summary,
                'sha256':{file.name:digest(file.read_bytes()) for file in sorted(area.iterdir())},
                'rows_distribution_round_route_ns':rows}

if __name__ == '__main__':
    area = Path(sys.argv[1])
    proof = json.loads((area/'proof.json').read_text())
    expected = {k:v['binding']['artifact_sha256'] for k,v in proof['images'].items()}
    print(json.dumps(measure(Path(__file__).with_name('caller.cpp').read_text(),
            {k:(area/(k+'.so')).read_bytes() for k in expected}, expected), sort_keys=True))
