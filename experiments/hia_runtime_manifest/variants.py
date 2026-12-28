"""Check nonconstant runtime identities in memory. Never execute or publish altered payloads."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path.cwd()))
from hepta.hia_program_selfhost import _sealed_executable
from tools.build_hia_cli_native import _native_selection, SOURCES
from tools.build_hia_machine_encoding import SOURCE
from tools.build_hia_source_build import admit_cold_build


def main(work):
    cold = (work / 'cold1.json').read_bytes()
    nested = json.loads(Path(json.loads(cold)['nested_report']).read_bytes())
    compiler = Path(nested['generations'][-1]['produced_image']).read_bytes()
    sources = admit_cold_build(compiler, cold)
    record = work / 'builder/build.json'
    pin = sha256(record.read_bytes()).hexdigest()
    programs = _native_selection(record, pin, compiler, cold, sources)['runtime_manifest']
    commands = []

    def run(role, data, status=0):
        fd, seals = _sealed_executable(programs[role])
        try:
            p = subprocess.run(['/proc/self/fd/' + str(fd)], cwd=work, input=data, env={'PATH': ''},
                               capture_output=True, pass_fds=(fd,), timeout=20)
        finally:
            os.close(fd)
        if seals & 15 != 15 or p.returncode != status or p.stderr or (status and p.stdout):
            raise ValueError((role, status, p.returncode, len(p.stdout), len(p.stderr)))
        commands.append(status)
        return p.stdout

    def digest(raw):
        value = run('digest', raw)
        if value != sha256(raw).digest():
            raise ValueError('digest mismatch')
        return value

    def render(key, request, original, changes):
        expected = json.loads(original)
        expected.update(changes)
        output = run('manifest', request)
        if output == original or output != (json.dumps(expected, indent=2, sort_keys=True) + '\n').encode():
            raise ValueError('incorrect response to changed bytes')
        variants[key] = {'before_sha256': sha256(original).hexdigest(), 'changed_fields': sorted(changes),
                         'after_sha256': sha256(output).hexdigest()}
        return output

    variants = {}
    cli = work / 'cli_native'
    machine = work / 'machine_encoding'
    compiler_sha = digest(compiler)
    child_hashes = []
    for tag, role, folder, source, image in (
            (b'C', 'control', cli / 'control', SOURCES['control'], 'cli-control.image.bin'),
            (b'F', 'format', cli / 'format', SOURCES['format'], 'cli-format.image.bin'),
            (b'E', 'encoder', machine, SOURCE, 'machine-encoding.image.bin')):
        content = Path(source).read_bytes()
        original = (folder / 'manifest.json').read_bytes()
        body = (folder / image).read_bytes()
        changed = content[:-1] + bytes([content[-1] ^ 1])
        source_sha = digest(changed)
        output = render(role, tag + compiler_sha + digest(body) + source_sha,
                        original, {'source_sha256': source_sha.hex()})
        if tag != b'E':
            child_hashes.append(digest(output))
    render('bundle', b'B' + b''.join(child_hashes), (cli / 'manifest.json').read_bytes(),
           {'control_manifest_sha256': child_hashes[0].hex(), 'format_manifest_sha256': child_hashes[1].hex()})
    full = bytes(range(256)) * 4096
    digest(full)
    run('digest', full + b'x', 3)
    for request in (b'', b'Z' + bytes(96), b'B' + bytes(96), b'E' + bytes(95),
                    b'C' + bytes(97), b'F' + bytes(64), b'B' + bytes(63)):
        run('manifest', request, 2)
    print(json.dumps({'schema': 'hepta.hia.runtime-manifest-variants.v1', 'status': 'PASS',
                      'variants': variants, 'published': False, 'digest_capacity_bytes': len(full),
                      'native_successes': commands.count(0), 'size_refusals': commands.count(3),
                      'format_refusals': commands.count(2)}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
