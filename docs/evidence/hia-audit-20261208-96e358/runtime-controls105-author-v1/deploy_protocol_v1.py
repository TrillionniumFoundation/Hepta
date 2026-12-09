CONFIG = {'archive': {'path': '/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign/verifier-runtime-v6-controls105-protocol-checkpoint-v1.tar.xz', 'bytes': 262008, 'sha256': 'b492c278f282933a86c3744028b6dd620394c9f0865fff370a517bdef320d4ab'}, 'members': {'AUTHORING-OBSERVATIONS.json': {'bytes': 640, 'sha256': 'c3d2901ab4f6ecb9f6cef2ea5f6320ac8259260d704ebd631cf2f77512d77047'}, 'AUTHORING-REVIEW.json': {'bytes': 7910, 'sha256': '8522f21e4c884e60ed8041562f85bd8fbbb28bf879ae8d9fa96feb7dd7457207'}, 'BASELINE.template.json': {'bytes': 15784, 'sha256': '41638dd7775f04be72dbe2a1ac3e0375ccb298828564253e7f03755d62a86bbc'}, 'DEPLOYMENT.json': {'bytes': 2630, 'sha256': '54f74126d417e09eb4117d2a3353a1be40c1d3906229bdfb329be376f6165623'}, 'FUNCTIONAL-FREEZING-PLAN.json': {'bytes': 19393, 'sha256': '7a6566fd4657d6377abb6455dff094213c768323dedb4386a2ce0b7c0bd5e721'}, 'FUNCTIONAL-FROM-ORIGINAL-102.diff': {'bytes': 30889, 'sha256': '49f6b5f998638e793e45a0debe13882b4641c54279072459aa1ffdf64456c887'}, 'FUNCTIONAL-REQUEST.template.json': {'bytes': 834, 'sha256': 'b79d0732554660ea9c7ef79632fc1dd4940169d58093e30b8294067697c92822'}, 'METHODS.json': {'bytes': 15072, 'sha256': 'e3f8f3b0233780d58e28ada134e81b246d03e5164880d58a84f212ba8118b3b7'}, 'PREPARATION-CONFIGURATION.json': {'bytes': 2697, 'sha256': 'e0e767952d85c210b109c48145e25b4ceb150aca6084dc7aaaeed43804877b3e'}, 'PREPARATION-FROM-ORIGINAL-102.diff': {'bytes': 32599, 'sha256': '3005e726b553380a7acf3a122bbbee1494520364ef867ebcecb11b7f29e96fff'}, 'PREPARATION-REQUEST.json': {'bytes': 895, 'sha256': '2a103cdd097476110be89359a34ce0940ee984c26445eb942cae19e95832f326'}, 'SELECTED-SOURCE.json': {'bytes': 975198, 'sha256': '982fc7b070689f93f52467d6d01916440f6f53646b5282f46bdb784d0380ab08'}, 'SOURCE-MATERIALIZER-AUTHORITY.original.json': {'bytes': 730, 'sha256': 'f690252ac15b8d3f80c6d26dfadf475580a6f852e516045afcd9a302fbee25e3'}, 'SOURCE-MATERIALIZER-RESULT.original.json': {'bytes': 70205, 'sha256': '281374bb35869b0efc08a965a86d3101b355e6fa2d0414edeb37c336ab7c6be0'}, 'bind_current_sources.py': {'bytes': 3787, 'sha256': '3f84ac3984c27ae08b558559c6b0445258e0b9dca3d5db88602ef57debd60ef0'}, 'freeze_functional_request.py': {'bytes': 8642, 'sha256': '3a60d92c135890ebab25731dcd286a025caeb8b199e87231ffdb9b8d519463ca'}, 'prepare_selected_source.py': {'bytes': 26178, 'sha256': '01b57a55a21b560b767bca3804064d17ed26d1ef4a886b21ef443de467b884cb'}, 'references/CURRENT-ROOT-AUTHOR-v2.json': {'bytes': 15209, 'sha256': '8c0f413ffced2bfa4d020994b7c6a27c5aacbf78e47b0cf4dc18928981304684'}, 'references/ORIGINAL-102-MANIFEST.json': {'bytes': 978427, 'sha256': 'b52a720cfa1487cec16f095e5c42db34b67c4ac6fbebc70bae28220546077a2b'}, 'references/ORIGINAL-102-OBSERVER.py': {'bytes': 8598, 'sha256': 'b0a480ce9dcb28ef0a4bc7c28d7706d3a6f052e8ac40d23dfbf2b6fcb68d82e0'}, 'references/ORIGINAL-102-RESULT.json': {'bytes': 30072, 'sha256': '99d3dad7eadd09cc8e6e1ab964929ee1a07d62d3e0c93321acb2ffa673bf76cc'}, 'references/ORIGINAL-STRICT-PROCESS-OWNER.py': {'bytes': 7896, 'sha256': '62f703626faf526b1c8adf642b6706318343e0734f2d28b74659c21f582a3f3f'}, 'run_controls105.py': {'bytes': 25269, 'sha256': '694ea509c6a1d80bd3488fa6214b1b5aaec06538fce64dbd6fd56b77a156f039'}}, 'deploy': ['prepare_selected_source.py', 'run_controls105.py', 'bind_current_sources.py', 'SELECTED-SOURCE.json', 'SOURCE-MATERIALIZER-AUTHORITY.original.json', 'PREPARATION-CONFIGURATION.json', 'PREPARATION-REQUEST.json'], 'target': '/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign/verifier-runtime-v6-controls105-protocol-v1', 'result': '/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign/verifier-runtime-v6-controls105-deployment-RESULT-v1.json'}

from pathlib import Path, PurePosixPath
import argparse, hashlib, io, json, os, stat, tarfile, time

START = time.monotonic()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def clock():
    require(time.monotonic() - START < 30, 'pure data deployment exceeded 30 seconds')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def stamp(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid,
            s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def read(path, expected=None):
    clock()
    require(path.is_absolute() and path.resolve(strict=True) == path, 'input path redirected')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and stat.S_IMODE(before.st_mode) == 0o600 and before.st_uid == os.getuid(),
                'input is not owned ordinary 0600')
        raw = stream.read(before.st_size + 1)
        require(len(raw) == before.st_size and stamp(os.fstat(stream.fileno())) == stamp(before),
                'input changed during complete read')
    require(stamp(path.lstat()) == stamp(before), 'input path changed')
    if expected is not None:
        require(pin(raw) == expected, 'input complete bytes differ: ' + str(path))
    clock()
    return raw, stamp(before)


def echild():
    try:
        os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    except ChildProcessError:
        return True
    raise ValueError('pure data deployer unexpectedly owns a child')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-sha256', required=True)
    args = parser.parse_args()
    own = Path(__file__).absolute()
    archive = Path(CONFIG['archive']['path'])
    target = Path(CONFIG['target'])
    output = Path(CONFIG['result'])
    require(not output.exists() and not output.is_symlink()
            and output.parent.resolve(strict=True) == output.parent, 'data result output is not new')
    os.umask(0o077)
    result = {'schema': 'hia.runtime.v6.controls105-create-only-deployment.v1',
              'passed': False, 'data_budget_seconds': 30, 'source_or_product_executed': False,
              'child_processes_started': 0, 'errors': [], 'target': str(target)}
    inputs = {}
    written = {}
    try:
        result['initial_echild'] = echild()
        raw, physical = read(own)
        require(pin(raw)['sha256'] == args.self_sha256, 'deployer source differs')
        inputs[str(own)] = (pin(raw), physical)
        archive_raw, physical = read(archive, {k: CONFIG['archive'][k] for k in ('bytes', 'sha256')})
        inputs[str(archive)] = (pin(archive_raw), physical)
        selected = {}
        with tarfile.open(fileobj=io.BytesIO(archive_raw), mode='r:xz') as tar:
            members = tar.getmembers()
            require(len(members) == len(CONFIG['members']), 'complete archive domain differs')
            found = set()
            for member in members:
                clock()
                path = PurePosixPath(member.name)
                require(member.isfile() and not member.issym() and not member.islnk()
                        and member.mode == 0o600 and not path.is_absolute()
                        and '..' not in path.parts and path.as_posix() == member.name
                        and member.name not in found, 'archive contains a non-canonical or duplicate member')
                found.add(member.name)
                expected = CONFIG['members'][member.name]
                stream = tar.extractfile(member)
                require(stream is not None, 'regular member stream missing')
                body = stream.read(member.size + 1)
                require(member.size == len(body) == expected['bytes'] and pin(body) == expected,
                        'complete member differs: ' + member.name)
                if member.name in CONFIG['deploy']:
                    selected[member.name] = body
            require(found == set(CONFIG['members']) and set(selected) == set(CONFIG['deploy']),
                    'archive or seven deployment members differ')
        require(not target.exists() and not target.is_symlink()
                and target.parent.resolve(strict=True) == target.parent, 'protocol directory is not new')
        target.mkdir(mode=0o700)
        root_mode = target.lstat()
        require(stat.S_IMODE(root_mode.st_mode) == 0o700 and root_mode.st_uid == os.getuid(),
                'new protocol directory mode differs')
        for name, raw in sorted(selected.items()):
            clock()
            require('/' not in name, 'deployment allowlist is flat')
            path = target / name
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
            with os.fdopen(fd, 'wb') as stream:
                stream.write(raw)
            got, physical = read(path, CONFIG['members'][name])
            require(got == raw, 'deployed full byte readback differs')
            written[name] = {'pin': pin(got), 'physical': physical}
        require({p.name for p in target.iterdir()} == set(selected), 'new protocol has an extra entry')
        for name, before in written.items():
            _, after = read(target / name, before['pin'])
            require(after == before['physical'], 'deployed input changed at terminal read')
        result['passed'] = True
    except BaseException as error:
        result['errors'].append(type(error).__name__ + ': ' + str(error))
    finally:
        terminal_errors = []
        for name, (expected, physical) in inputs.items():
            try:
                _, after = read(Path(name), expected)
                require(after == physical, 'fixed deployer input changed')
            except BaseException as error:
                terminal_errors.append({'path': name, 'error': repr(error)})
        try:
            result['terminal_echild'] = echild()
        except BaseException as error:
            terminal_errors.append({'domain': 'terminal ECHILD', 'error': repr(error)})
        result['written'] = written
        result['terminal_errors'] = terminal_errors
        result['elapsed_seconds'] = time.monotonic() - START
        result['passed'] = bool(result['passed'] and not result['errors'] and not terminal_errors
                                and result['elapsed_seconds'] <= 30)
        raw = (json.dumps(result, sort_keys=True, indent=2) + '\n').encode()
        with output.open('xb') as stream:
            stream.write(raw)
        print(json.dumps({'passed': result['passed'], 'files': len(written),
                          'result': str(output), **pin(raw)}, sort_keys=True))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
