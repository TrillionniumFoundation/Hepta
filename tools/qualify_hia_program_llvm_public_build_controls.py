"""Mechanical rejection and old-profile exclusion on the actual final public product."""
from pathlib import Path
import argparse,ctypes as C,hashlib,json,signal,struct,time,traceback
from tools.qualify_hia_program_llvm_public_build import BuildFixture
from tools.qualify_hia_program_llvm_public_support import wire,call,native,q,WORK,GUARD,ZERO,pin
from tools.hia_program_llvm_public_original_fixtures import small
from hepta.hia_program import verify_program
def main():
    ap=argparse.ArgumentParser()
    for key in ('root-build','public-build','output'):ap.add_argument('--'+key,type=Path,required=True)
    a=ap.parse_args();signal.alarm(300);a.output.mkdir()
    f=BuildFixture(a.root_build,a.public_build);rows=[]
    report=dict(schema='hia.program-llvm.public-build.mechanical-controls.v1',passed=False,groups=rows,public=pin(f.path.read_bytes()),recursive_algorithm_leaves=64,whole_public_llvm_qualified=False)
    save=lambda:(a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    began=time.monotonic()
    try:
        source=f.value(verify_program(small(7)).canonical_bytes);output=f.value(str(a.output/'after-rejections.so'))
        w,out=f.session();entry=native(f.lib,'hia_program_llvm_public_build')
        good=wire(b'HIACVPB1',0,256);struct.pack_into('<3Q',good,16,*source);struct.pack_into('<3Q',good,64,*output)
        def digest(buf):return hashlib.sha256(memoryview(buf).cast('B')).hexdigest()
        context_before=digest(w);root_before=digest(f.owner.context)
        cases=[('bad-magic',bytes(256)),('short',good[:255]),('long',good+b'\0')]
        for at,value,label in [(8,2,'bad-op'),(40,1,'ir-a'),(48,1,'ir-b'),(56,1,'ir-c'),(232,1,'reserved-232'),(240,1,'reserved-240'),(248,1,'reserved-248'),(16,0,'missing-document-a'),(24,0,'missing-document-b'),(32,0,'missing-document-c'),(64,0,'missing-output-a'),(72,0,'missing-output-b'),(80,0,'missing-output-c')]:
            frame=bytearray(good);struct.pack_into('<Q',frame,at,value);cases.append((label,frame))
        cleanup=wire(b'HIACVPB1',1,256);cases.append(('cleanup-without-construction',cleanup))
        for at in (16,64,112,208,248):
            frame=bytearray(cleanup);struct.pack_into('<Q',frame,at,1);cases.append(('cleanup-reserved-'+str(at),frame))
        for name,frame in cases:
            C.memset(out,0xa5,len(out));before=digest(out);rc=call(entry,frame,out,w,WORK)
            assert rc==0xfffffffd and digest(out)==before and digest(w)==context_before and digest(f.owner.context)==root_before,(name,rc)
            rows.append(dict(case=name,passed=True,returncode=rc,complete_output_and_context_unchanged=True));save()
        for magic in (b'HIAMVBC1',b'HIACVPC1',b'HIACVPL1',b'HIAMVCB1',b'HIAMVCB2'):
            frame=wire(magic,0,256);C.memset(out,0xa5,len(out));before=digest(out)
            rc=call(f.entry,frame,out,w,WORK)
            assert rc==0xfffffffd and digest(out)==before and digest(w)==context_before and digest(f.owner.context)==root_before,(magic,rc)
            rows.append(dict(case='old-profile-refused-'+magic.decode(),passed=True,returncode=rc,complete_output_and_context_unchanged=True));save()
        for export in ('hia_clang_value_compile','hia_program_llvm','hia_program_llvm_metadata','hia_clang_compile'):
            try:getattr(f.lib,export)
            except AttributeError:pass
            else:raise AssertionError(('old_export',export))
            rows.append(dict(case='old-export-absent-'+export,passed=True));save()
        rc=call(entry,good,out,w,WORK);data=out.raw
        cap=f.v.keep(data)if q.get(data,96)==1 else ZERO
        assert rc==0 and data[:8]==b'HIAPBUR1' and q.get(data,8)==0 and q.get(data,48)==1 and q.get(data,120)==1 and q.get(data,80)==0 and cap!=ZERO
        assert q.get(w,GUARD)==0 and q.get(f.owner.context,72)==f.active
        f.sessions.pop();assert(a.output/'after-rejections.so').is_file()
        rows.append(dict(case='same-native-session-usable-after-all-rejections',passed=True))
        f.close();report.update(passed=True,retired=True,wall_seconds=time.monotonic()-began);save()
    except BaseException as exc:
        report.update(error=repr(exc),traceback=traceback.format_exc(),wall_seconds=time.monotonic()-began);save();raise
    print('PUBLIC_NATIVE_BUILD_CONTROLS_PASS',len(rows),flush=True)
if __name__=='__main__':main()
