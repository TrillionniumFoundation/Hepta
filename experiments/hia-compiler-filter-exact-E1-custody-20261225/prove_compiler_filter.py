"""Fresh compiler-only artifact custody; never execute emitted noncompiler bytes."""
import argparse,gzip,json
from pathlib import Path
from hashlib import sha256
from tools import qualify_hia_selfhost as build
from tools import qualify_hia_selfhost_cli as cli
from tools.hia_selfhost_names import profile_source
from tools.build_hia_json_preflight import admit_cold_build
from hepta.hia_agent_assembly import assemble_program

H=lambda b:sha256(b).hexdigest()
E1_SHA='763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60'
E1_SOURCE_SHA='e05dea693c85c7e6f5a9ebbb40019bd908893520e28c1cfddbc299ed87ff153e'
COLD_SHA='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
NESTED_SHA='2c7ca72d49a10559785a2a97aa948ac0ed079eda624a0a248690e15f79b12010'
B3_SHA='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
OBS_SHA='830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30'
def req(x,message):
    if not x:raise AssertionError(message)
def main():
    p=argparse.ArgumentParser()
    for name in ('compiler','cold','nested_gzip','observer','output'):
        p.add_argument('--'+name.replace('_','-'),dest=name,required=True,type=lambda x:Path(x).resolve())
    a=p.parse_args();a.output.mkdir(); directory=a.output
    req(H(a.compiler.read_bytes())==B3_SHA and H(a.cold.read_bytes())==COLD_SHA and H(a.observer.read_bytes())==OBS_SHA,'original historical pins')
    source_manifest=admit_cold_build(a.compiler.read_bytes(),a.cold.read_bytes())
    req(len(source_manifest)==5418,'complete historical source admission')
    raw=gzip.decompress(a.nested_gzip.read_bytes());req(H(raw)==NESTED_SHA,'exact original nested report')
    historical=json.loads(raw);req(historical['status']=='SELF_HOSTED_FIXED_CORE_PASS' and len(historical['checks'])==5157 and all(historical['checks'].values()) and len(historical['executable_cli_observations'])==145,'original actual observations')
    obs=historical['executable_cli_observations']
    historical_cases={x['case']:x.get('native',x) for x in obs[:24]}
    first=historical_cases['original-cli-E1-build']
    req(first['produced_sha256']==E1_SHA and first['input_sha256']==E1_SOURCE_SHA and first['image_sha256']==B3_SHA,'original E1 receipt')
    for name in ('E2','E3'):req(historical_cases[name]['output_sha256']==E1_SHA and historical_cases[name]['returncode']==0,'historical fixed point')
    src=profile_source(build.SOURCE.read_bytes(),'selfhost_exec')
    req(H(src)==E1_SOURCE_SHA,'exact explicit executable compiler source')
    build.NATIVE_OBSERVER=a.observer
    e1,receipt=build.compile_stage(directory,'fresh-E1',a.compiler,src,output_extension='.elf')
    e2,receipt2=build.compile_stage(directory,'fresh-E1-fill255',a.compiler,src,workspace_fill=255,output_extension='.elf')
    executable=e1.read_bytes()
    req(executable==e2.read_bytes() and H(executable)==E1_SHA,'fresh actual exact historical compiler filter')
    inspection=cli.inspect_executable(executable);req(inspection['interpreter'] is None and not inspection['dynamic_loader'] and not inspection['libc'],'static compiler ELF')
    e1.chmod(0o700)
    rows=[]
    def direct(name,data):
        receipt,output=build.invoke(directory,'B3-'+name,a.compiler,data)
        req(receipt['status']=='returned' and receipt['source_unchanged'] and receipt['abi_status']==0,'actual B3 direct observation')
        result=receipt['core_u32']
        if result in (build.INVALID,build.NO_SPACE):
            req(receipt['output_unchanged'] and output==b'\xa5'*build.CAPACITY,'transactional direct refusal')
            return result,b'',receipt
        req(0<result<=build.CAPACITY and output[result:]==b'\xa5'*(build.CAPACITY-result),'direct compiler output extent/canary')
        return result,output[:result],receipt
    def observed(name,data,expected,status,direct_receipt=None,old_case=None,arguments=()):
        # Only this exact compiler filter executable is ever executed. Raw
        # output remains bytes (not chmod'd or invoked).
        req(H(e1.read_bytes())==E1_SHA,'pin before actual compile-only invocation')
        receipt,output=cli.execute(directory,'filter-'+name,e1,data,empty_path=True,arguments=arguments)
        req(receipt['returncode']==status and receipt['cleanup']['complete'] and receipt['stderr_hex']=='' and output==expected,('compiler-only output comparison',name,receipt['returncode']))
        req(receipt['status']==('OWNED_PROCESS_COMPLETED' if status==0 else 'QUALIFICATION_FAILED'),'owned process result')
        if old_case:
            old=historical_cases[old_case];req(old['input_sha256']==H(data) and old['output_sha256']==H(output) and old['returncode']==status,'original exact receipt agreement')
        rows.append({'case':name,'input_sha256':H(data),'input_bytes':len(data),'output_sha256':H(output),'output_bytes':len(output),
             'returncode':status,'historical_case':old_case,'direct_B3_receipt':direct_receipt,'fresh_filter_receipt':receipt})
    # Fresh fixed-point compiler bytes only, no output executable invoked.
    observed('self-source',src,executable,0,receipt,'E2')
    reference=historical['independent_executable_cli_reference']
    echo=reference['echo_source'].encode()
    valid=[('echo-flat',echo,None),('echo-executable-output-only',profile_source(echo,'selfhost_exec'),'echo-compile-E1'),
           ('bytesum-flat',build.SAMPLE.read_bytes(),None)]
    for name,data,prior in valid:
        checked=assemble_program(data)
        result,output,receipt=direct(name,data)
        req(result not in (build.INVALID,build.NO_SPACE),'valid original independent Core source admitted')
        observed(name,data,output,0,receipt,prior)
        rows[-1]['independent_Core_sha256']=checked.sha256
        if name=='echo-executable-output-only':rows[-1]['output_ELF_metadata_only']=cli.inspect_executable(output)
    bad=[('empty',b'','empty'),('bad-header',b'bad','bad-header'),('bad-utf8',b'\xff','bad-utf8'),
         ('undefined-ssa',echo.replace(b'ret(v5)',b'ret(v999)'),None)]
    for name,data,prior in bad:
        try:assemble_program(data)
        except ValueError:pass
        else:raise AssertionError(('independent malformed input accepted',name))
        result,output,receipt=direct(name,data);req(result==build.INVALID and not output,'direct B3 rejects malformed')
        observed(name,data,b'',2,receipt,prior)
    limit=cli.padded_source(reference['limit_source'].encode());req(len(limit)==build.CAPACITY,'historical exact capacity input')
    checked=assemble_program(limit);req(checked.sha256==reference['padded_core_sha256'],'exact independent original padded fixture')
    result,output,receipt=direct('exact-input-cap',limit);req(result not in (build.INVALID,build.NO_SPACE),'exact source cap accepted')
    observed('exact-input-cap',limit,output,0,receipt,'input-exact-limit')
    rows[-1]['independent_Core_sha256']=checked.sha256
    observed('unexpected-argument',b'',b'',64,None,'argument',arguments=['unexpected'])
    observed('input-overflow',b' '*(build.CAPACITY+1),b'',3,None,'input-overflow')
    req(H(e1.read_bytes())==E1_SHA,'compiler filter unchanged after all actual observations')
    out={'status':'PASS_COMPILER_ONLY','historical_nested_sha256':NESTED_SHA,'historical_cli_observations':145,
      'admitted_source_pins':len(source_manifest),'original_compiler_sha256':B3_SHA,'historical_cold_sha256':COLD_SHA,
      'original_observer_sha256':OBS_SHA,'fresh_E1_source_sha256':H(src),'fresh_E1_sha256':H(executable),'fresh_E1_bytes':len(executable),
      'fresh_two_compiles_byte_identical':True,'inspection':inspection,'cases':rows,
      'generated_noncompiler_program_executions':0,'fresh_compiler_output_execution':False,
      'default_or_worker_activation':False,'whole_native_delivery_qualified':False,'current_cold_qualification_inherited':False}
    (directory/'REPORT.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    print(json.dumps({k:v for k,v in out.items() if k!='cases'},sort_keys=True))
if __name__=='__main__':main()
