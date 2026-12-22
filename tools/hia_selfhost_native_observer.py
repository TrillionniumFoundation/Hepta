"""Host supervision of the HIA-emitted native byte-ABI observers.

This is an explicit qualification transport, not a compiler, parser, production
activation or security sandbox. Each call execs a new sealed immutable ELF and
loads a flat image RW-to-RX, or lets glibc load exact sealed shared-ELF bytes.
The independent Python loader remains available for generation and differential
controls. Parent-owned size-sealed shared output preserves real writes after native traps. No child is reused.
"""
from __future__ import annotations
from contextlib import contextmanager
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
PACKER = ROOT/'examples/hia_bootstrap/native_observer_packer.hepta'
LIMIT = 1 << 20
WORKSPACE_FIELDS = (0,8,16,24,40,48,56,64,72,80,88,96,104,112,224,248,1024)


def digest(data):
    return sha256(data).hexdigest()


def independent_reference():
    """VM executes the actual HIA ELF packer, before any B0 is generated."""
    from tools.generate_hia_native_observer import reference_image
    return independent_packer_reference(PACKER, reference_image())


def independent_packer_reference(packer, image):
    """Construct immutable Core by width, then freshly verify/execute every VM window."""
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import execute_program
    from tools.hia_selfhost_bulk import Body
    packer_source = Path(packer).read_bytes()
    packer_body = packer_source.decode().split('\n', 1)[1]
    observations, cores = [], {}
    # Only immutable Core construction is shared. execute_program still
    # re-verifies the Core and creates a fresh VM and owned buffers per window.
    for begin in range(0, len(image), 128):
        end = min(begin + 128, len(image))
        width = end - begin
        if width not in cores:
            # v0 is the public usize offset; Body starts after that SSA value.
            body = Body(1); owners = []; views = []
            for count in (0, len(image), 0):
                owner = body.value('buffer', 'buffer.new', [body.const('usize', count)])
                view = body.value('mutbuf', 'borrow.mut', [owner])
                owners.append(owner); views.append(view)
            body.effect('buffer.fill', [views[1], body.const('u8', 165)])
            body.effect('loan.end', [views[0]])
            views[0] = body.value('readbuf', 'borrow.read', [owners[0]])
            result = body.value('u32', 'call', views, {'function': 'f0'})
            values = [result]
            for offset in range(width):
                at = body.value('usize', 'int.add.checked', ['v0', body.const('usize', offset)])
                values.append(body.value('u8', 'buffer.load', [views[1], at]))
            for view in views: body.effect('loan.end', [view])
            for owner in owners: body.effect('owner.drop', [owner])
            returns = ','.join(['u32'] + ['u8'] * width)
            wrapper = ('hia-asm.v1 hepta.hia.program.v8 observer_reference\n'
                + 'fn reference_entry(v0:usize) -> (' + returns + ') effects(alloc,read,write,trap) entry(b0)\n'
                + 'block b0(v0:usize)\n' + body.text() + '  ret(' + ','.join(values) + ')\nend\n'
                + packer_body)
            cores[width] = assemble_program(wrapper.encode())
        checked = cores[width]
        observed = execute_program(checked, 'reference_entry', [begin])
        if observed.get('status') != 'returned' or observed['values'] != [len(image), *image[begin:end]]:
            raise AssertionError('independent VM did not reproduce exact observer ELF window')
        observations.append({'begin': begin, 'end': end, 'vm_core_sha256': checked.sha256,
                             'vm_arguments': [begin], 'result': observed})
    if Path(packer).read_bytes() != packer_source:
        raise AssertionError('independent observer packer source changed')
    return {'before_B0': True, 'packer_source_sha256': digest(packer_source),
        'vm_windows': observations, 'expected_image_sha256': digest(image),
        'expected_image_bytes': len(image), 'every_output_byte_compared': True,
        'whole_stack_rewritten_in_hia': False, 'all_input_equivalence_proved': False}


def build(directory, compiler, reference):
    return build_packer(directory, compiler, reference, PACKER, 'native-observer')


def build_packer(directory, compiler, reference, packer_source, stem):
    """Compile and execute the given HIA packer; compare all emitted bytes to its pre-B0 VM."""
    if stem not in ('native-observer', 'native-elf-observer'):
        raise ValueError('unknown fixed observer packer')
    from tools.qualify_hia_selfhost import compile_stage, invoke
    directory = Path(directory)
    packer, compilation = compile_stage(directory, stem+'-packer', compiler, Path(packer_source).read_bytes())
    execution, output = invoke(directory, stem+'-emit', packer, b'')
    size = reference['expected_image_bytes']
    if (execution.get('status') != 'returned' or execution.get('abi_status') != 0
            or execution.get('core_u32') != size or not execution.get('source_unchanged')
            or digest(output[:size]) != reference['expected_image_sha256']):
        raise AssertionError('HIA packer output differs from independent VM')
    executable = directory/(stem+'.elf')
    executable.write_bytes(output[:size])
    executable.chmod(0o700)
    receipt = {'compiler_sha256':digest(Path(compiler).read_bytes()),
        'source_sha256':digest(Path(packer_source).read_bytes()), 'executable_sha256':digest(output[:size]),
        'independent_reference_before_B0':reference['before_B0'],
        'native_compilation':compilation, 'native_emission':execution,
        'production_activated':False, 'whole_stack_rewritten_in_hia':False}
    (directory/(stem+'-build.json')).write_text(json.dumps(receipt,sort_keys=True,separators=(',', ':'))+'\n')
    return executable, receipt


def _validate_frame_parameters(image, source, capacity, workspace_size, workspace_fill, output_fd=None):
    """Check the unchanged byte ABI without constructing a request."""
    if (not isinstance(image, bytes) or not 0 < len(image) <= 4*LIMIT
            or not isinstance(source, bytes) or len(source) > LIMIT
            or type(capacity) is not int or not 0 <= capacity <= LIMIT
            or type(workspace_size) is not int or not 0 <= workspace_size <= LIMIT
            or type(workspace_fill) is not int or not 0 <= workspace_fill <= 255
            or (output_fd is not None and (type(output_fd) is not int or not 3 <= output_fd <= 2147483647))):
        raise ValueError('native observer frame exceeds the unchanged byte ABI limits')


def frame(image, source, capacity, workspace_size, workspace_fill, output_fd=None):
    _validate_frame_parameters(image, source, capacity, workspace_size, workspace_fill, output_fd)
    return b'HIAOBS02'+struct.pack('<6Q',len(image),len(source),capacity,workspace_size,workspace_fill,
        (1<<64)-1 if output_fd is None else output_fd)+image+source


def execute(executable_bytes, request, *, cwd, timeout=20, arguments=(), output_fd=None):
    """Exec exact sealed bytes, with binary stdin/stdout; never interpret them."""
    fd = os.memfd_create('hia-native-observer', os.MFD_ALLOW_SEALING)
    try:
        view = memoryview(executable_bytes)
        while view:
            written = os.write(fd, view)
            if written <= 0:
                raise OSError('short observer image write')
            view = view[written:]
        fcntl.fcntl(fd, getattr(fcntl,'F_ADD_SEALS',1033), 15)
        if fcntl.fcntl(fd, getattr(fcntl,'F_GET_SEALS',1034)) & 15 != 15:
            raise OSError('observer image sealing failed')
        return subprocess.run(['/proc/self/fd/'+str(fd), *arguments], input=request,
            cwd=cwd, capture_output=True, timeout=timeout, pass_fds=(fd,) if output_fd is None else (fd,output_fd),
            env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'})
    finally:
        os.close(fd)


@contextmanager
def shared_output(initial, enabled):
    if not enabled:
        yield None
        return
    descriptor=os.memfd_create('hia-native-output',os.MFD_ALLOW_SEALING)
    try:
        os.ftruncate(descriptor,max(1,len(initial)))
        at=0
        while at<len(initial):
            written=os.pwrite(descriptor,initial[at:],at)
            if written<=0:raise OSError('short shared output preimage write')
            at+=written
        fcntl.fcntl(descriptor,getattr(fcntl,'F_ADD_SEALS',1033),7)
        if fcntl.fcntl(descriptor,getattr(fcntl,'F_GET_SEALS',1034)) & 7 != 7:
            raise OSError('shared output extent sealing failed')
        yield descriptor
    finally:
        os.close(descriptor)


def read_capture(descriptor,capacity):
    data=bytearray()
    while len(data)<capacity:
        chunk=os.pread(descriptor,capacity-len(data),len(data))
        if not chunk:raise OSError('short shared output observation')
        data.extend(chunk)
    return bytes(data)


def invoke(directory, label, observer, image, source, *, capacity, workspace_size, workspace_fill,
           output_initial=None, observe_trap_writes=False, compiler_observation=None,
           image_format="flat-x86-64"):
    if image_format not in ('flat-x86-64', 'seed-shared', 'linked-selfhost'):
        raise ValueError('unknown fixed observer image format')
    if compiler_observation is not None and image_format != 'flat-x86-64':
        raise ValueError('compiler workspace observation requires the original flat image')
    shared_library = image_format != 'flat-x86-64'
    transport = ('HIA-emitted-glibc-ELF-observer-v1' if shared_library
                 else 'HIA-emitted-static-ELF-observer-v2')
    directory, image, observer = Path(directory), Path(image), Path(observer)
    image_bytes, executable = image.read_bytes(), observer.read_bytes()
    # Validate before creating a file descriptor or serializing large buffers.
    _validate_frame_parameters(image_bytes,source,capacity,workspace_size,workspace_fill)
    if compiler_observation is not None:
        from tools.hia_selfhost_compiler_observation import validate_capture
        validate_capture(compiler_observation, image_bytes, source,
                         'flat-x86-64', capacity, workspace_size)
    initial = b'\xa5'*capacity if output_initial is None else output_initial
    if not isinstance(initial,bytes) or len(initial)!=capacity:
        raise ValueError('output preimage must match the capacity')
    with shared_output(initial,output_initial is not None or observe_trap_writes) as capture_fd:
        payload = frame(image_bytes,source,capacity,workspace_size,workspace_fill,capture_fd)
        input_path = directory/(label+'.input.bin')
        output_path = directory/(label+'.output.bin')
        input_path.write_bytes(source)
        request = {'format':image_format, 'transport':transport,
            'image':str(image.resolve()), 'image_sha256':digest(image_bytes),
            'source':str(input_path.resolve()), 'source_sha256':digest(source),
            'capacity':capacity, 'workspace_size':workspace_size, 'workspace_fill':workspace_fill,
            'observer_sha256':digest(executable),'shared_output_fd':capture_fd,
            'observe_trap_writes':observe_trap_writes,'output_initial_sha256':digest(initial), 'frame_sha256':digest(payload),
            'output':str(output_path.resolve())}
        if compiler_observation is not None:
            request['compiler_function_observation'] = compiler_observation.request
        request_raw = (json.dumps(request,sort_keys=True)+'\n').encode()
        (directory/(label+'.request.json')).write_text(request_raw.decode())
        began = time.monotonic_ns()
        output = b''
        try:
            try:
                process = execute(executable,payload,cwd=directory,output_fd=capture_fd)
            except subprocess.TimeoutExpired as exc:
                stderr = exc.stderr or b''
                if exc.stdout:
                    (directory/(label+'.failure-stdout.raw')).write_bytes(exc.stdout)
                result = {'status':'timeout','wall_limit_seconds':20}
            else:
                stderr = process.stderr
                if process.returncode:
                    if process.stdout:
                        (directory/(label+'.failure-stdout.raw')).write_bytes(process.stdout)
                    result = {'status':'child_failed','returncode':process.returncode,
                        'stderr':stderr.decode('utf-8','replace')[-4096:]}
                else:
                    raw = process.stdout
                    if len(raw) != 24+len(source)+capacity+workspace_size or raw[:8] != b'HIAOBR02' or stderr:
                        (directory/(label+'.failure-stdout.raw')).write_bytes(raw)
                        result = {'status':'protocol_failed','returncode':0,
                            'response_bytes':len(raw),'response_sha256':digest(raw),
                            'error':'native observer response framing differs'}
                    else:
                        returned, elapsed = struct.unpack_from('<2Q',raw,8)
                        actual_source = raw[24:24+len(source)]
                        output = raw[24+len(source):24+len(source)+capacity]
                        workspace = raw[24+len(source)+capacity:]
                        output_path.write_bytes(output)
                        if actual_source != source:
                            (directory/(label+'.modified-source.bin')).write_bytes(actual_source)
                        result = {'status':'returned','result_u64':returned,'abi_status':returned>>32,
                            'return_encoding':('packed-ABI-status-and-u32' if image_format == 'seed-shared' else 'zero-extended-u32'),'core_u32':returned & 0xffffffff,
                            'source_sha256':request['source_sha256'],'image_sha256':request['image_sha256'],
                            'output_sha256':digest(output),'source_unchanged':actual_source==source,
                            'output_unchanged':output==initial,
                            'workspace_header':{str(at):int.from_bytes(workspace[at:at+8],'little')
                                for at in WORKSPACE_FIELDS if workspace_size>=at+8},
                            'native_elapsed_ns':elapsed,'forbidden_compiler_modules_loaded':[],
                            'loader_operations':('HIA-emitted ELF; sealed exec and image; glibc ELF relocation and symbol loader; fixed ABI call' if shared_library else 'HIA-emitted static ELF; sealed exec; RW-to-RX image; fixed ABI call'),
                            'limits':{'cpu_seconds':10,'address_bytes':256<<20,'core_dumpable':False,
                                'stack_bytes':8<<20,'output_capacity':capacity,'workspace_bytes':workspace_size}}
                        if compiler_observation is not None:
                            workspace_path = directory/(label+'.compiler-workspace.bin')
                            response_path = directory/(label+'.compiler-response.bin')
                            with workspace_path.open('xb') as stream:
                                stream.write(workspace)
                            with response_path.open('xb') as stream:
                                stream.write(raw)
                            result['compiler_workspace_capture'] = {
                                'schema':'hepta.hia.compiler-workspace-capture.v1',
                                'path':str(workspace_path.resolve()), 'bytes':len(workspace),
                                'sha256':digest(workspace),'request_sha256':digest(request_raw)}
        finally:
            capture=None
            if capture_fd is not None:
                capture=read_capture(capture_fd,capacity)
        if capture is not None and result.get('status')=='returned' and capture!=output:
            raise AssertionError('returned output differs from actual shared mapping')
        if observe_trap_writes:
            if capture is None or len(capture)!=capacity:
                raise AssertionError('shared output observation unavailable')
            output=capture
            output_path.write_bytes(output)
            result['shared_output_observation']={
                'available':True,'initial_sha256':request['output_initial_sha256'],'observed_sha256':digest(output),
                'observed_bytes':len(output),'unchanged':output==initial,
                'capture_origin':'parent-owned size-sealed memfd, mapped by actual native child'}
        result.update(case=label,input_sha256=request['source_sha256'],input_bytes=len(source),
            artifact_sha256=request['image_sha256'],format=image_format,runner_sha256=request['observer_sha256'],
            wall_elapsed_ns=time.monotonic_ns()-began,transport=request['transport'],
            fresh_native_exec=True,successor_process_reuse=False)
        if observer.read_bytes()!=executable or image.read_bytes()!=image_bytes or input_path.read_bytes()!=source:
            raise AssertionError('native observer or immutable inputs changed')
        (directory/(label+'.stdout.log')).write_text(json.dumps(result,sort_keys=True)+'\n')
        (directory/(label+'.stderr.log')).write_bytes(stderr)
        (directory/(label+'.receipt.json')).write_text(json.dumps(result,separators=(',', ':'),sort_keys=True)+'\n')
        return result, output
