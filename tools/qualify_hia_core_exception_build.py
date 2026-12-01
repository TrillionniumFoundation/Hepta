"""Build the HIA policy with a retained native compiler and link its carrier."""
from pathlib import Path
import argparse, ctypes, hashlib, importlib.util, json, shlex, shutil, subprocess, sys, sysconfig, time
from tools.qualify_hia_selfhost import compile_stage

def pin(path):
    raw = Path(path).read_bytes()
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def build(root, compiler, compiler_sha, output, cc=None):
    source = root/'examples/hia_bootstrap/core_exception.hepta'
    carrier = root/'hepta/native/core_exception_mechanical.c'
    inputs = {str(p): pin(p) for p in (compiler, source, carrier)}
    include = Path(sysconfig.get_path('include'))
    headers = {str(p.relative_to(include)):pin(p) for p in sorted(include.rglob('*.h')) if p.is_file()}
    exports={name:bool(getattr(ctypes.pythonapi,name,None)) for name in
             ('_PyUnicode_JoinArray','_PySuper_Lookup','PyObject_GetOptionalAttr')}
    if not exports['_PyUnicode_JoinArray'] or (sys.version_info[:2]>=(3,14) and not all(exports.values())):
        raise AssertionError({'required_full_ABI_exports':exports})
    if inputs[str(compiler)]['sha256'] != compiler_sha:
        raise AssertionError('compiler pin mismatch')
    output.mkdir(mode=0o700, exist_ok=False)
    retained = output/'inputs'
    retained.mkdir()
    for original in (compiler, source, carrier):
        destination = retained/original.name
        with destination.open('xb') as stream:
            stream.write(original.read_bytes())
    start = time.monotonic_ns()
    image, receipt = compile_stage(output, 'core_exception', compiler, source.read_bytes())
    assembly = output/'policy.S'
    assembly.write_text('.section .text\n.balign 16\n'
        '.global hia_core_exception_policy\n.hidden hia_core_exception_policy\n'
        '.type hia_core_exception_policy,@function\n'
        'hia_core_exception_policy:\n.incbin '+json.dumps(str(image))+'\n'
        '.global hia_core_exception_policy_end\n.hidden hia_core_exception_policy_end\n'
        'hia_core_exception_policy_end:\n'
        '.size hia_core_exception_policy, .-hia_core_exception_policy\n'
        '.section .note.GNU-stack,"",@progbits\n')
    extension = output/('_hia_core_exception_mechanical'+sysconfig.get_config_var('EXT_SUFFIX'))
    command = shlex.split(cc or sysconfig.get_config_var('CC')) + [
        '-shared', '-fPIC', '-O2', '-Wall', '-Wextra', '-Werror',
        '-I'+str(include), str(carrier), str(assembly),
        '-Wl,-z,noexecstack,-z,relro,-z,now', '-o', str(extension)]
    cc_path = shutil.which(command[0])
    if cc_path is None:
        raise FileNotFoundError('configured mechanical compiler: '+command[0])
    cc_binary = pin(Path(cc_path).resolve())
    process = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    (output/'compile.stdout').write_bytes(process.stdout)
    (output/'compile.stderr').write_bytes(process.stderr)
    report = {'schema': 'hepta.core-exception-native-build.v1', 'passed': False,
              'scope': 'constructor policy and object primitives; whole Python API is not replaced',
              'inputs': inputs, 'native_compile_receipt': receipt,
              'python': sys.version, 'executable': sys.executable,
              'python_binary': pin(Path(sys.executable).resolve()), 'command': command,
              'cc_binary': cc_binary, 'cc_path': cc_path,
              'python_headers': headers, 'include_root': str(include),
              'actual_full_ABI_exports':exports,
              'cc_returncode': process.returncode, 'cc_stdout': pin(output/'compile.stdout'),
              'cc_stderr': pin(output/'compile.stderr')}
    def save():
        (output/'build.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    save()
    if process.returncode:
        raise AssertionError(process.stderr.decode(errors='backslashreplace'))
    spec = importlib.util.spec_from_file_location('_hia_core_exception_mechanical', extension)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if module.policy_image() != image.read_bytes() or module.DEFAULT_CODE != 'E_HIA_PROGRAM':
        raise AssertionError('embedded image/literal mismatch')
    segments = subprocess.check_output(['readelf', '-lW', str(extension)], text=True)
    (output/'segments.txt').write_text(segments)
    if any('RWE' in line for line in segments.splitlines()) or 'GNU_STACK' not in segments:
        raise AssertionError('unexpected segment permissions')
    if any(pin(Path(p)) != before for p, before in inputs.items()):
        raise AssertionError('source/compiler changed')
    if any(pin(include/p) != before for p, before in headers.items()):
        raise AssertionError('Python ABI headers changed')
    report.update(passed=True, image=pin(image), extension=pin(extension),
                  embedded_image_equal=True, source_and_compiler_unchanged=True,
                  total_wall_ns=time.monotonic_ns()-start)
    save()
    print(json.dumps({'passed': True, 'image': report['image'], 'extension': report['extension']}), flush=True)
    return extension

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--compiler-sha', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--cc')
    args = parser.parse_args()
    build(args.root, args.compiler, args.compiler_sha, args.output, args.cc)
