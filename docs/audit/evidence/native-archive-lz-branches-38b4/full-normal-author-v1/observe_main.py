"""Observe the unchanged ordinary module entry without replacing author functions."""
from pathlib import Path
import hashlib, json, os, runpy, shutil, sys, traceback

source=Path(sys.argv[1]).resolve()
evidence=Path(sys.argv[2]).resolve()
opened=set()
commands=[]
error=None
native_executed=False
def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def audit(event,args):
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        opened.add(os.fsdecode(os.path.abspath(args[0])))
    elif event=='subprocess.Popen':
        executable,argv,cwd,env=args
        executable=os.fsdecode(executable)
        if executable not in ('as','objcopy','nm','objdump'):
            raise RuntimeError('unexpected executable in source-only ordinary author: '+executable)
        commands.append({'executable':executable,'resolved':shutil.which(executable),'argv':list(argv),'cwd':os.fsdecode(cwd) if cwd is not None else None})
sys.path.insert(0,str(source))
sys.addaudithook(audit)
try:
    runpy.run_module('tools.generate_hia_cold_master_archive',run_name='__main__')
except BaseException as exc:
    error={'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()}
    raise
finally:
    modules={}
    for name,module in sorted(tuple(sys.modules.items())):
        if name in ('hepta','tools') or name.startswith(('hepta.','tools.')):
            filename=getattr(module,'__file__',None)
            if filename is None:
                modules[name]={'namespace_paths':list(getattr(module,'__path__',()))}
                continue
            p=Path(filename).resolve()
            relative=p.relative_to(source)
            modules[name]={'path':str(relative),**pin(p.read_bytes())}
    record={'schema':'native.archive-lz.normal-author.child-observation.v1','entry':'runpy.run_module(tools.generate_hia_cold_master_archive,run_name=__main__)','source':str(source),'error':error,'loaded_modules':modules,'open_paths':sorted(opened),'host_tool_commands':commands,'hia_native_products_executed':0,'host_tool_scope':'original as/objcopy/nm/objdump template construction only'}
    with (evidence/'capture.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
