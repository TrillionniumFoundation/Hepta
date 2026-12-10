"""Qualify protocol-03 alias policy bytes and the retained no-replace syscall.

This explicit component fixture compiles the actual generated Worker DAG with
the supplied original compiler. It compares complete native/VM buffers and
executes the actual policy's linkat/fsync/close requests on private files.
It neither constructs a Worker installation nor grants whole-Worker qualification.
"""
from __future__ import annotations

import argparse
import ctypes
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def qualify(compiler: Path, output: Path):
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from tests import hia_worker_release_alias_controls as controls
    from tools.qualify_hia_selfhost import compile_stage

    compiler = compiler.resolve(strict=True)
    output = output.resolve()
    output.mkdir(mode=0o700)
    source = ROOT/"examples/hia_bootstrap/worker_install_dag.hepta"
    inputs = {path: path.read_bytes() for path in (
        compiler, source,
        ROOT/"tools/generate_hia_worker_install_owner.py",
        ROOT/"tools/generate_hia_worker_install_recipes.py",
        ROOT/"tools/generate_hia_worker_install_mcp_profile.py",
        ROOT/"tools/generate_hia_worker_install_workspace.py",
        ROOT/"examples/hia_bootstrap/release_member_sources.tsv",
        ROOT/"tests/hia_worker_release_alias_controls.py",
        Path(__file__).resolve(),
    )}
    if len(inputs[compiler]) != 641344 or sha256(inputs[compiler]).hexdigest() != "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9":
        raise ValueError("qualification requires the original unchanged B3 compiler")
    started = time.monotonic()
    image, compile_report = compile_stage(output, "actual-worker-install-dag", compiler, inputs[source])
    raw = image.read_bytes()
    mapped = NativeHiaJsonImage(raw, sha256(raw).hexdigest())
    rows = []

    def observe(label, state, request=bytes(128)):
        expected = controls.vm("stage", state, request=request)
        request_buffer = ctypes.create_string_buffer(request, len(request))
        answer = ctypes.create_string_buffer(128)
        scratch = ctypes.create_string_buffer(bytes(state), len(state))
        code = mapped._entry(request_buffer, len(request), answer, 128, scratch, len(state))
        actual = code, answer.raw, scratch.raw
        if request_buffer.raw != request or actual != expected:
            raise ValueError("full native/VM policy observation differs: "+label)
        rows.append({"case": label, "returned": code,
                     "request": controls.fingerprint(request),
                     "before": controls.fingerprint(bytes(state)),
                     "output_hex": actual[1].hex(),
                     "after": controls.fingerprint(actual[2]),
                     "complete_native_VM_equal": True})
        return code, actual[1], bytearray(actual[2])

    put, word = controls.put, controls.word
    physical = []
    bit_controls = {"count":0,"case_stream_sha256":None}
    header_controls = {"count":0,"native_calls":0,"case_stream_sha256":None}
    try:
        for index in range(4):
            state = controls.fixture(index)
            code, answer, after = observe("registered-alias-"+str(index), state)
            if (code, word(after, 0), word(answer, 0)) != (1, 1400, 319):
                raise ValueError("registered whole-product alias refused")
        state = controls.workspace_fixture()
        code, answer, after = observe("workspace-initial-release-member", state)
        selected = next(row for row in controls.initial_rows()
                        if row[0] == controls.WORKSPACE_MAPPING[0])
        if ((code, word(after, 0), word(answer, 0)) != (1, 1400, 319)
                or (word(after, 1072), word(after, 1184), word(after, 1080))
                   != (selected[1], 0, selected[2])):
            raise ValueError("initial release workspace alias refused or selected a different source")
        for label, state in controls.workspace_refusals():
            code, answer, after = observe("refuse-workspace-" + label, state)
            if (code, word(after, 0), word(answer, 0), word(answer, 8)) != (1, 99999, 60, 65):
                raise ValueError("invalid initial release alias admitted: " + label)
        for label, state in controls.refusals():
            code, answer, after = observe("refuse-"+label, state)
            if (code, word(after, 0), word(answer, 0), word(answer, 8)) != (1, 99999, 60, 65):
                raise ValueError("invalid alias admitted: "+label)

        state = controls.fixture()
        name = b"hia-mcp-service"
        state[controls.PAYLOAD:controls.PAYLOAD+len(name)] = name
        put(state, 1500048, 20)
        put(state, 1500080, len(name))
        code, answer, after = observe("original-duplicate-publication", state)
        if (code, word(answer, 0), word(answer, 8)) != (1, 60, 65):
            raise ValueError("ordinary duplicate refusal changed")

        for matched in (False, True):
            state = controls.fixture()
            put(state, 0, 5921)
            state[1820200:1820232] = bytes(range(32))
            state[4096:4128] = bytes(range(32)) if matched else bytes(reversed(range(32)))
            code, answer, after = observe("whole-digest-"+str(matched), state)
            expected = (1, 5902, 72) if matched else (1, 99999, 60)
            if (code, word(after, 0), word(answer, 0)) != expected:
                raise ValueError("original digest comparison changed")

        # Same committed alias, followed by an actual next import node. The
        # node cursor is the original payload end, never the reserved name.
        state = controls.fixture()
        next_at = word(state, 1500088)
        next_name = b"hia-mcp-service"
        next_node = struct.pack("<4Q", 11, 3, 0, len(next_name)) + next_name
        state[next_at:next_at+len(next_node)] = next_node
        put(state, 1500008, next_at+len(next_node)-(2 << 20))
        put(state, 1500016, 2)
        _, _, state = observe("alias-before-terminal", state)
        put(state, 0, 5917)
        put(state, 1820016, 1002)
        put(state, 1820024, 9839443)
        _, _, state = observe("alias-terminal-registry", state)
        if word(state, 1500032) != next_at or word(state, 1599904) != 5:
            raise ValueError("alias changed the next-node cursor or publication count")
        _, _, state = observe("next-node-imports-original", state)
        if (word(state, 1500040), word(state, 1500032),
                word(state, 1048576+3*64), word(state, 1048576+3*64+16)) != (
                2, next_at+len(next_node), 101, 9415990):
            raise ValueError("following import selected alias instead of original release")

        libc = ctypes.CDLL(None, use_errno=True)
        libc.linkat.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                               ctypes.c_char_p, ctypes.c_int]
        libc.linkat.restype = ctypes.c_int
        all_mappings = (*controls.MAPPINGS, controls.WORKSPACE_MAPPING)
        def alias_fixture(index):
            return controls.fixture(index) if index < len(controls.MAPPINGS) else controls.workspace_fixture()
        for index, (member, destination, mode) in enumerate(all_mappings):
            directory = output/("physical-"+str(index))
            directory.mkdir(mode=0o700)
            payload = (member+"\n").encode()+bytes(range(256))
            for exists in (False, True):
                candidate=payload+b'new bytes must not replace the first publication' if exists else payload
                path = directory/destination
                before = path.read_bytes() if exists else None
                identity = path.stat() if exists else None
                directory_fd = os.open(directory, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
                temporary_fd = os.open(directory, os.O_RDWR|os.O_TMPFILE, 0o600)
                source_fd=os.memfd_create('alias-retained-source',os.MFD_ALLOW_SEALING)
                digest_fd=os.memfd_create('alias-expected-digest',os.MFD_ALLOW_SEALING)
                try:
                    if os.write(source_fd,candidate)!=len(candidate) or os.write(digest_fd,sha256(candidate).digest())!=32:
                        raise ValueError('short retained source fixture write')
                    for descriptor in (source_fd,digest_fd):
                        fcntl.fcntl(descriptor,1033,15)
                        if fcntl.fcntl(descriptor,1034)&15!=15:
                            raise ValueError('retained source fixture is not sealed')
                    copied=os.pread(source_fd,len(candidate),0)
                    if copied!=candidate or os.write(temporary_fd, copied) != len(candidate):
                        raise ValueError("short fixture write")
                    os.fchmod(temporary_fd, mode)
                    os.fsync(temporary_fd)
                    state = alias_fixture(index)
                    if index < len(controls.MAPPINGS):
                        selected_index = next(i for i, row in enumerate(controls.RETAINED) if row[0] == member)
                        selected_row = 1600000 + selected_index * 160
                    else:
                        selected_row = controls.workspace_row_offset()
                    put(state, selected_row, source_fd)
                    put(state, selected_row + 8, len(candidate))
                    put(state,controls.HANDLE,source_fd)
                    put(state,controls.HANDLE+16,len(candidate))
                    put(state,controls.DIGEST_HANDLE,digest_fd)
                    _, _, state = observe("physical-admission-%d-%s" % (index,exists), state)
                    if (word(state,1072),word(state,1080),word(state,1184))!=(source_fd,len(candidate),0):
                        raise ValueError('native alias selected a different retained source')
                    # This is an explicit phase fixture: copying is complete.
                    # The actual original policy chooses every publish syscall.
                    put(state, 0, 5913)
                    put(state, 1820064, temporary_fd)
                    put(state, 1820008, directory_fd)
                    put(state, 1820016, source_fd)
                    put(state, 1820024, len(candidate))
                    raw_name = destination.encode()
                    state[1820600:1820600+len(raw_name)+1] = raw_name+b"\0"
                    _, answer, state = observe("physical-link-request-%d-%s" % (index,exists), state)
                    if (word(answer,0),word(answer,8),word(answer,24),word(answer,40),word(answer,56)) != (265,temporary_fd,directory_fd,4096,204):
                        raise ValueError("unexpected native publication syscall")
                    empty_at, name_at = word(answer,16), word(answer,32)
                    if state[empty_at] != 0 or bytes(state[name_at:name_at+len(raw_name)+1]) != raw_name+b"\0":
                        raise ValueError("native publication path differs")
                    returned = libc.linkat(temporary_fd,b"",directory_fd,raw_name,4096)
                    error = ctypes.get_errno() if returned else 0
                    put(state,8,(-error)&((1 << 64)-1) if returned else 0)
                    _, answer, state = observe("physical-link-observed-%d-%s" % (index,exists), state)
                    if exists:
                        now=path.stat()
                        if error != 17 or (word(answer,0),word(answer,8)) != (60,74):
                            raise ValueError("existing destination did not fail with EEXIST")
                        if path.read_bytes()!=before or (now.st_dev,now.st_ino,now.st_mode,now.st_nlink)!=(identity.st_dev,identity.st_ino,identity.st_mode,identity.st_nlink):
                            raise ValueError("refused publication changed existing file")
                    else:
                        if returned or (word(answer,0),word(answer,8)) != (74,directory_fd):
                            raise ValueError("new exact file publication failed")
                        os.fsync(directory_fd)
                        put(state,8,0)
                        _, answer, state=observe("physical-fsync-%d" % index,state)
                        if (word(answer,0),word(answer,8))!=(3,temporary_fd):
                            raise ValueError("publication did not close temporary descriptor")
                        os.close(temporary_fd);temporary_fd=-1
                        put(state,8,0)
                        _, answer, state=observe("physical-close-file-%d" % index,state)
                        if (word(answer,0),word(answer,8))!=(3,directory_fd):
                            raise ValueError("publication did not close directory descriptor")
                        os.close(directory_fd);directory_fd=-1
                        put(state,8,0)
                        _, _, state=observe("physical-terminal-%d" % index,state)
                        alias_row=1600000+4*160
                        logical=controls.ALIAS_PREFIX+destination.encode()
                        if (word(state,1599904)!=5 or word(state,alias_row)!=source_fd
                                or word(state,alias_row+8)!=len(candidate)
                                or word(state,alias_row+16)!=len(logical)
                                or bytes(state[alias_row+32:alias_row+32+len(logical)])!=logical):
                            raise ValueError("completed file missing logical alias row")
                        actual=path.read_bytes()
                        if actual!=candidate or path.stat().st_mode&0o777!=mode:
                            raise ValueError("published complete bytes or mode differ")
                    if os.pread(source_fd,len(candidate),0)!=candidate or fcntl.fcntl(source_fd,1034)&15!=15:
                        raise ValueError('retained source changed after terminal publication')
                    physical.append({"source_member":member,"destination":destination,
                        "mode":mode,"source":controls.fingerprint(candidate),
                        "actual":controls.fingerprint(path.read_bytes()),
                        "existing_destination":exists,"kernel_errno":error,
                        "retained_source_sealed_and_unchanged":True,
                        "existing_identity_unchanged":True if exists else None})
                finally:
                    if temporary_fd>=0:os.close(temporary_fd)
                    if directory_fd>=0:os.close(directory_fd)
                    os.close(source_fd);os.close(digest_fd)
        # Every bit of every fixed payload is compared with the independent
        # fixed mapping specification. No one-bit alternative is registered.
        bit_stream=sha256()
        registered={member.encode()+b'\0'+destination.encode()
                    for member,destination,_ in all_mappings}
        for index,(member,destination,_) in enumerate(all_mappings):
            payload=member.encode()+b'\0'+destination.encode()
            for offset in range(len(payload)):
                for bit in range(8):
                    changed=bytearray(payload);changed[offset]^=1<<bit
                    if bytes(changed) in registered:
                        raise ValueError('one-bit negative is a registered payload')
                    state=alias_fixture(index)
                    state[controls.PAYLOAD:controls.PAYLOAD+len(changed)]=changed
                    before=bytes(state)
                    request=ctypes.create_string_buffer(128)
                    answer=ctypes.create_string_buffer(128)
                    scratch=ctypes.create_string_buffer(before,len(before))
                    code=mapped._entry(request,128,answer,128,scratch,len(before))
                    expected=bytearray(before);put(expected,0,99999)
                    expected_answer=struct.pack('<8Q',60,65,0,0,0,0,0,0)+bytes(64)
                    if code!=1 or request.raw!=bytes(128) or answer.raw!=expected_answer or scratch.raw!=expected:
                        raise ValueError('exact-payload native rejection differs')
                    bit_stream.update(struct.pack('<3Q',index,offset,bit)+bytes(changed)+answer.raw)
                    bit_controls['count']+=1
        bit_controls['case_stream_sha256']=bit_stream.hexdigest()

        # The one retained header function's only representation change is
        # naming each guard's fixed reads. Execute both full source closures
        # against every single-bit change in every observed byte, plus size
        # boundaries. Both complete input/output/state buffers must agree.
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_artifact_publication import document
        header_images=[]
        try:
            for label,protocol in (('original','02'),('current','03')):
                prefix='def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:\n    return artifact_header(w,get(w,16))\n\n'
                text=render_assembly(document(prefix+controls.function_source('artifact_header',protocol,
                                             compact_header=label!='original'),
                                             'worker_header_'+label)).encode()
                path,receipt=compile_stage(output,'header-'+label,compiler,text)
                data=path.read_bytes()
                header_images.append(NativeHiaJsonImage(data,sha256(data).hexdigest()))
                header_controls[label]={'source':controls.fingerprint(text),
                                        'image':controls.fingerprint(data),
                                        'compile_limits':receipt['limits']}
            fields=((49176,8,4194656),(49328,8,17179869188),(49336,8,232),
                (49344,8,4194536),(49352,8,4194536),(49360,8,120),(49368,8,120),
                (49376,8,4),(49384,8,412316860425),(49392,4,1),
                (49396,8,6217584620943264072),(49404,4,0),
                (49408,8,3552306853973150024),(49416,8,1),(49424,8,4194656),
                (49432,8,4194672),(49440,8,16),(49448,8,128),(49456,8,96),
                (49464,8,24),(49472,8,0),(49480,8,0),(49488,8,63),(49496,8,0))
            baseline=bytearray(65536);put(baseline,16,512)
            addresses=[]
            for at,width,value in fields:
                baseline[at:at+width]=value.to_bytes(width,'little')
                addresses.extend(range(at,at+width))
            if len(addresses)!=len(set(addresses)):
                raise ValueError('header control fields overlap')
            def variants():
                yield 'valid',bytes(baseline)
                for at in addresses:
                    for bit in range(8):
                        changed=bytearray(baseline);changed[at]^=1<<bit
                        yield str(at)+':'+str(bit),bytes(changed)
                for size in (0,351,352,353,367,368,369,511,512,(1<<64)-1):
                    changed=bytearray(baseline);put(changed,16,size)
                    yield 'size:'+str(size),bytes(changed)
            header_stream=sha256()
            for label,state in variants():
                results=[]
                for executable in header_images:
                    request=ctypes.create_string_buffer(bytes([0xA5])*128,128)
                    answer=ctypes.create_string_buffer(bytes([0xA5])*128,128)
                    scratch=ctypes.create_string_buffer(state,len(state))
                    code=executable._entry(request,128,answer,128,scratch,len(state))
                    if request.raw!=bytes([0xA5])*128 or answer.raw!=bytes([0xA5])*128 or scratch.raw!=state:
                        raise ValueError('readonly native header changed a complete buffer')
                    results.append(code);header_controls['native_calls']+=1
                if results[0]!=results[1] or results[0] not in (0,1) or (label=='valid' and results!=[1,1]):
                    raise ValueError('original/current native header result differs')
                header_stream.update(label.encode()+b'\0'+state+bytes(results))
                header_controls['count']+=1
            header_controls['case_stream_sha256']=header_stream.hexdigest()
            header_controls['observed_field_bytes']=len(addresses)
        finally:
            for executable in header_images:
                del executable._entry
                executable._mapping.close()
        if ctypes.string_at(mapped._image_address,len(raw)) != raw:
            raise ValueError("mapped executable changed")
        for path, value in inputs.items():
            if path.read_bytes()!=value:
                raise ValueError("qualification input changed")
        result={"schema":"hepta.hia.worker-release-alias-component.v1","passed":True,
            "scope":"actual native policy and private no-replace filesystem phase fixtures",
            "whole_worker_qualified":False,"all_eleven_mcp_qualified":False,
            "compiler":controls.fingerprint(inputs[compiler]),
            "actual_dag_source":controls.fingerprint(inputs[source]),
            "actual_dag_image":controls.fingerprint(raw),
            "native_calls":len(rows)+bit_controls['count']+header_controls['native_calls'],
            "full_state_native_VM_calls":len(rows),
            "calls":rows,"physical_publications":physical,
            "exact_payload_bit_controls":bit_controls,"retained_header_controls":header_controls,
            "all_inputs_unchanged":True,"native_mapping_unchanged":True,
            "compile_limits":compile_report["limits"],
            "elapsed_seconds":time.monotonic()-started}
        (output/"RESULT.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
        print(json.dumps({k:result[k] for k in ("passed","native_calls","elapsed_seconds","actual_dag_image")},sort_keys=True),flush=True)
        return result
    finally:
        del mapped._entry
        mapped._mapping.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    qualify(args.compiler,args.output)


if __name__=="__main__":
    sys.path.insert(0,str(ROOT))
    main()

