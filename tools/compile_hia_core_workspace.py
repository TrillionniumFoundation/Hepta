"""Explicit host workspace custody -> HIA names/graph -> native Core compiler.

The workspace is inline and closed: no filesystem import discovery or package
manager, no high-level resolver, no reference-policy fallback. Selecting the
workspace JSON image also replaces host framing, fact encoding and Core JSON
materialization. The explicit complete pipeline runs full primitive Core
admission before the existing mandatory bounded native compiler. General Core
support and filesystem/build/install custody remain OPEN; no path silently
falls back or changes the default selection.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from hepta.hia_core_module_graph_native import installed_module_graph, link_workspace, MAX_BYTES
from tools.compile_hia_core_json import compile_core


def _seal_code_descriptor(descriptor):
    """Require actual Linux kernel seals before executing captured code bytes."""
    import fcntl
    seals=(getattr(fcntl,'F_SEAL_WRITE',0x0008)|getattr(fcntl,'F_SEAL_GROW',0x0004)
           |getattr(fcntl,'F_SEAL_SHRINK',0x0002)|getattr(fcntl,'F_SEAL_SEAL',0x0001))
    fcntl.fcntl(descriptor,getattr(fcntl,'F_ADD_SEALS',1033),seals)
    observed=fcntl.fcntl(descriptor,getattr(fcntl,'F_GET_SEALS',1034))
    if type(observed) is not int or observed&seals!=seals:
        raise OSError('native workspace executable lacks complete kernel seals')


def compile_workspace(wire, graph_manifest, frontend_manifest, compiler, output, *, output_profile='elf', workspace_json_manifest=None, pipeline_manifest=None):
    if output_profile != 'elf':
        raise ValueError('workspace public scalar exports require explicit ELF output; no silent export stripping')
    if pipeline_manifest is not None:
        if any(value is not None for value in (graph_manifest,frontend_manifest,compiler,workspace_json_manifest)):
            raise ValueError('select only the complete native pipeline; no mixed image or fallback selection')
        return compile_pipeline(wire,pipeline_manifest,output)
    if workspace_json_manifest is not None:
        from hepta.hia_core_workspace_json_native import installed_workspace_json, link_workspace as native_link
        if graph_manifest is not None:
            raise ValueError('select exactly one workspace image; no fallback manifest')
        manifest=workspace_json_manifest
        native=installed_workspace_json(str(manifest))
        selected_link=native_link
    else:
        manifest=graph_manifest
        native=installed_module_graph(str(manifest))
        selected_link=link_workspace
    pin = manifest.read_bytes()
    verified, receipt = selected_link(wire, native=native)
    image = compile_core(verified.canonical_bytes, frontend_manifest, compiler, output, output_profile=output_profile)
    if manifest.read_bytes() != pin:
        raise ValueError('Core module graph manifest changed during build')
    receipt['workspace_json_manifest_sha256' if workspace_json_manifest is not None else 'graph_manifest_sha256']=sha256(pin).hexdigest()
    receipt.update(status='NATIVE_LINKED_CORE_COMPILED',
                   output_profile=output_profile, output_sha256=sha256(image.read_bytes()).hexdigest())
    (output/'workspace.receipt.json').write_text(json.dumps(receipt, indent=2, sort_keys=True)+'\n')
    return image


def compile_pipeline(wire,manifest_path,output,*,_deadline=None,
                     _manifest_sha256=None,_source_context=None,_scalar_record=False):
    """Host custody for one trusted local pipeline, not an untrusted sandbox."""
    import time
    deadline=time.monotonic()+20
    import os,platform,stat,struct,tempfile
    from tools.build_hia_core_workspace_pipeline import SCHEMA,SOURCES,current_sources,PROFILE,BUNDLE_LIMIT
    from hepta.hia_core_module_graph_native import CoreModuleRejected
    from hepta.hia_json_preflight_native import _unique_manifest_pairs
    from hepta.hia_program_selfhost import (
        SelfhostBuildRejected,_path,_read,_OutputDirectory,_sealed_executable,_run,_digest)
    from hepta.artifact_publication import publish_verified,verify_published,withdraw_own_link
    source_helpers=None;source_context=None;capture=None;symbols=None
    selected=(_deadline is not None,_manifest_sha256 is not None,_source_context is not None)
    if type(_scalar_record) is not bool or (_scalar_record and not all(selected)):
        raise SelfhostBuildRejected('E_HIA_SELFHOST_PROFILE',
            'the scalar record wrapper requires its complete private source context')
    if any(selected):
        import math
        if (not all(selected) or type(_deadline) not in (int,float)
                or not math.isfinite(_deadline) or not _digest(_manifest_sha256)):
            raise SelfhostBuildRejected('E_HIA_SELFHOST_PIN',
                'the source wrapper requires its complete independent pin and finite deadline')
        # Even a private caller cannot extend the original local twenty seconds.
        deadline=min(deadline,_deadline)
        if _scalar_record:
            from hepta import hia_scalar_record_pipeline_source as source_helpers
        else:
            from hepta import hia_complete_pipeline_source as source_helpers

    def remaining():
        budget=deadline-time.monotonic()
        if budget<=0:
            raise SelfhostBuildRejected('E_HIA_SELFHOST_TIMEOUT',
                'native workspace pipeline exhausted its original wall-time budget')
        return budget

    def host_publication():
        # This entry has no native-publication selection or independent owner.
        # Do not inherit a new execution authority through the shared helper.
        if os.environ.get('HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST'):
            raise ValueError('native workspace pipeline does not select a publication owner')
        if source_helpers is not None:
            source_helpers._unselected()
            if source_context is not None:
                source_helpers._loaded_source_binding(source_context['source_root'],sources)

    if platform.system()!='Linux' or platform.machine()!='x86_64':
        raise ValueError('native workspace pipeline requires Linux x86-64')
    if type(wire) is not bytes or len(wire)>MAX_BYTES:
        raise ValueError('native workspace pipeline requires <=8 MiB immutable JSON wire bytes')
    host_publication()
    remaining()
    manifest_path=_path(manifest_path);output=_path(output)
    manifest=_read(manifest_path,1<<20)
    manifest_raw=manifest.raw
    remaining()
    if _manifest_sha256 is not None and sha256(manifest_raw).hexdigest()!=_manifest_sha256:
        raise SelfhostBuildRejected('E_HIA_SELFHOST_PIN',
            'complete pipeline manifest differs from the independent operator SHA256')
    metadata=json.loads(manifest_raw,object_pairs_hook=_unique_manifest_pairs);sources=current_sources()
    remaining()
    if (type(metadata) is not dict or metadata.get('schema')!=SCHEMA
            or metadata.get('status')!='NATIVE_WORKSPACE_PIPELINE_BUILT' or metadata.get('profile')!=PROFILE
            or metadata.get('mandatory_complete_primitive_Core_admission') is not True
            or metadata.get('source_manifest')!=sources
            or metadata.get('source_sha256')!={name:sources.get(name) for name in SOURCES}
            or metadata.get('executable_path')!='hia-workspace-compile'):
        raise ValueError('native workspace pipeline source identity mismatch')
    if source_helpers is not None:
        source_context=source_helpers._admit_context(_source_context,wire,sources,deadline)
    executable=_read(manifest_path.parent/'hia-workspace-compile',BUNDLE_LIMIT)
    code=executable.raw
    remaining()
    if (not 64<=len(code)<=BUNDLE_LIMIT or sha256(code).hexdigest()!=metadata.get('executable_sha256')
            or code[:7]!=b'\x7fELF\x02\x01\x01' or struct.unpack_from('<HH',code,16)!=(2,62)):
        raise ValueError('native workspace pipeline executable identity mismatch')
    if output.exists() or output.is_symlink():
        raise ValueError('native workspace pipeline output must be a new directory')

    def check_inputs():
        remaining()
        if (_read(manifest.path,1<<20)!=manifest
                or _read(executable.path,BUNDLE_LIMIT)!=executable
                or current_sources()!=sources):
            raise ValueError('native workspace pipeline custody changed during compilation')
        host_publication()
        if _scalar_record:
            source_helpers._check_context_inputs(source_context,sources,deadline)
        remaining()

    parent=_OutputDirectory(output.parent)
    parent_identity=parent.identity
    directory=None;temporary=None;descriptor=None;created=None
    staged=[];reopened=[];failure=None
    try:
        parent.check()
        remaining()
        temporary=tempfile.TemporaryDirectory(prefix='.hia-workspace-',dir=parent.anchor)
        folder=Path(temporary.name)
        try:
            descriptor,seals=_sealed_executable(code)
        except (SelfhostBuildRejected,TypeError) as error:
            if isinstance(error,SelfhostBuildRejected) and error.code!='E_HIA_SELFHOST_CAPTURE':
                raise
            raise OSError('native workspace executable lacks complete kernel seals or exact capture') from error
        if type(seals) is not int or seals&15!=15:
            raise OSError('native workspace executable lacks complete kernel seals')
        parent.check()
        try:
            # Shared custody bounds stdout to 1 MiB, stderr to 64 KiB, writes
            # the entire immutable input and owns leader/group cleanup. Its
            # child receives the original deadline, not a fresh twenty seconds.
            obj,capture=_run(descriptor,wire,remaining(),folder,deadline=deadline)
        except SelfhostBuildRejected as error:
            if error.code=='E_HIA_SELFHOST_COMPILE' and type(error.capture) is dict:
                if error.capture.get('returncode')==2:
                    raise CoreModuleRejected('mandatory native workspace policy/representation/semantic refusal') from error
                if error.capture.get('returncode')==3:
                    raise OverflowError('native workspace pipeline byte or arena capacity') from error
                raise OSError('native workspace pipeline execution failed: '+str(error.capture.get('returncode'))) from error
            raise
        remaining()
        if not 64<=len(obj)<=1<<20 or obj[:7]!=b'\x7fELF\x02\x01\x01' or struct.unpack_from('<HH',obj,16)!=(1,62):
            raise ValueError('native workspace pipeline did not return an ELF object')
        if source_helpers is not None:
            symbols=source_helpers._inspect_capture_and_object(
                wire,obj,capture,source_context,deadline)
        check_inputs()
        parent.check()
        receipt={'schema':'hepta.hia.core-workspace-pipeline-compilation.v1','status':'NATIVE_LINKED_CORE_COMPILED',
            'workspace_sha256':sha256(wire).hexdigest(),'output_sha256':sha256(obj).hexdigest(),
            'manifest_sha256':sha256(manifest_raw).hexdigest(),'executable_sha256':sha256(code).hexdigest(),
            'host_payload_decoder_materializer_renderer_and_semantic_checker':False,
            'mandatory_native_semantic_compiler':True,'sealed_code_descriptor':True,
            'mandatory_complete_primitive_Core_admission':True,
            'host_filesystem_build_install_custody':True,'whole_native_delivery_qualified':False,'production_activated':False}
        if source_context is not None:
            # Preserve the actual _run observation; never manufacture complete
            # stream, exit or cleanup flags from an object header or hash.
            receipt['capture']=capture
            receipt['operator_manifest']=metadata
            receipt['binary_inventory']=symbols
            receipt['source_export']={
                'context':source_context,
                'loaded_source_sha256':{name:sources[name] for name in
                    source_helpers._loaded_source_binding(source_context['source_root'],sources)},
                'hosted_Core_admission_and_workspace_framing':True,
                'inner_native_payload_scope_only':True,'source_export_only':True,'object_only':True,
                'generated_object_executed':False,'operator_pin_is_correctness_proof':False,
                'machine_refinement_proved':False,'installed_worker_qualified':False,'Agent_MCP_integrated':False}
        payloads=(('core.o',obj),('workspace.receipt.json',(json.dumps(receipt,indent=2,sort_keys=True,allow_nan=False)+'\n').encode('utf-8')))
        for name,raw in payloads:
            remaining()
            stage=folder/name
            with os.fdopen(os.open(stage,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC,0o600),'wb') as stream:
                stream.write(raw);stream.flush();os.fsync(stream.fileno())
            info=stage.stat()
            staged.append((stage,name,raw,(info.st_dev,info.st_ino)))
        parent.check()
        remaining()
        os.mkdir(output.name,mode=0o700,dir_fd=parent.fd)
        info=os.stat(output.name,dir_fd=parent.fd,follow_symlinks=False)
        created=(info.st_dev,info.st_ino)
        directory=_OutputDirectory(output)
        if directory.identity!=created:
            raise ValueError('native workspace output directory changed before publication')
        for stage,name,raw,_identity in staged:
            host_publication();parent.check();directory.check();remaining()
            publish_verified(stage,directory.anchor/name,raw)
        check_inputs()
        for stage,name,raw,_identity in staged:
            host_publication();parent.check();directory.check();remaining()
            verify_published(stage,output/name,raw)
        parent.check();directory.check();remaining()
        # Both complete bodies were independently read back before discarding
        # their private staging links. They are not semantic proof receipts.
        temporary.cleanup();temporary=None
        parent.check();directory.check();remaining()
        # Disarm each released handle before close: never retry a numeric fd
        # whose close outcome may be uncertain. Cleanup is inside the same
        # failure/rollback path and the final deadline includes these closes.
        saved_descriptor=descriptor;descriptor=None;os.close(saved_descriptor)
        remaining()
        saved_directory=directory;directory=None;saved_directory.close()
        remaining()
        saved_parent=parent;parent=None;saved_parent.close()
        remaining()
    except BaseException as error:
        failure=error
        if source_helpers is not None:
            # Preserve the first failing _run receipt through the existing
            # rc2/rc3 exception translation. A missing observation stays absent.
            observed=capture
            if observed is None:
                observed=getattr(error,'capture',None)
            if observed is None and error.__cause__ is not None:
                observed=getattr(error.__cause__,'capture',None)
            if type(observed) is dict:
                error.pipeline_capture=observed
        rollback_parent=parent;rollback_directory=directory
        if created is not None:
            # A failure after successful final close must not leave a success
            # receipt. Reopen only the same ordinary directory inodes; a moved
            # or replaced pathname is not fresh authority to remove anything.
            try:
                if rollback_parent is None:
                    rollback_parent=_OutputDirectory(output.parent);reopened.append(rollback_parent)
                if rollback_parent.identity!=parent_identity:
                    raise ValueError('workspace parent identity changed before rollback')
                if rollback_directory is None:
                    rollback_directory=_OutputDirectory(output);reopened.append(rollback_directory)
                if rollback_directory.identity!=created:
                    raise ValueError('workspace output identity changed before rollback')
            except BaseException as cleanup_error:
                error.add_note('Workspace rollback custody unavailable: '+str(cleanup_error))
                rollback_parent=None;rollback_directory=None
        if rollback_directory is not None and rollback_directory.identity==created:
            for stage,name,_raw,identity in reversed(staged):
                try:
                    destination=rollback_directory.anchor/name
                    if stage.exists() and not os.environ.get('HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST'):
                        withdraw_own_link(stage,destination)
                    else:
                        # Staging cleanup may already have removed this name.
                        # Only our recorded inode may be withdrawn; a competing
                        # writer's replacement is never knowingly removed.
                        info=destination.lstat()
                        if stat.S_ISREG(info.st_mode) and (info.st_dev,info.st_ino)==identity:
                            destination.unlink()
                except FileNotFoundError:
                    pass
                except BaseException as cleanup_error:
                    error.add_note('Workspace publication rollback failed: '+str(cleanup_error))
        if created is not None and rollback_parent is not None:
            try:
                info=os.stat(output.name,dir_fd=rollback_parent.fd,follow_symlinks=False)
                if (info.st_dev,info.st_ino)==created:
                    os.rmdir(output.name,dir_fd=rollback_parent.fd)
            except FileNotFoundError:
                pass
            except BaseException as cleanup_error:
                error.add_note('Workspace directory rollback failed: '+str(cleanup_error))
        raise
    finally:
        cleanup_failure=None
        for cleanup in (
                (lambda:os.close(descriptor)) if descriptor is not None else None,
                directory.close if directory is not None else None,
                temporary.cleanup if temporary is not None else None,
                parent.close if parent is not None else None,
                *(item.close for item in reversed(reopened))):
            if cleanup is not None:
                try:
                    cleanup()
                except BaseException as cleanup_error:
                    original=failure if failure is not None else cleanup_failure
                    if original is None:
                        cleanup_failure=cleanup_error
                    else:
                        original.add_note('Workspace resource cleanup failed: '+str(cleanup_error))
        if failure is None and cleanup_failure is not None:
            raise cleanup_failure
    return output/'core.o'

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    for name in ('frontend-manifest','compiler'):
        p.add_argument('--'+name,type=Path)
    selection=p.add_mutually_exclusive_group(required=True)
    selection.add_argument('--graph-manifest',type=Path)
    selection.add_argument('--workspace-json-manifest',type=Path)
    selection.add_argument('--pipeline-manifest',type=Path)
    p.add_argument('--output-profile', choices=('elf',), default='elf')
    a = p.parse_args()
    if a.pipeline_manifest is not None:
        if a.frontend_manifest is not None or a.compiler is not None:p.error('complete pipeline cannot select separate frontend/compiler')
    elif a.frontend_manifest is None or a.compiler is None:p.error('separate workspace images require frontend-manifest and compiler')
    with a.source.open('rb') as f: wire = f.read(MAX_BYTES + 1)
    print(compile_workspace(wire, a.graph_manifest.resolve() if a.graph_manifest else None,
                            a.frontend_manifest.resolve() if a.frontend_manifest else None,
                            a.compiler.resolve() if a.compiler else None,
                            a.output if a.pipeline_manifest else a.output.resolve(),
                            output_profile=a.output_profile,
                            workspace_json_manifest=a.workspace_json_manifest.resolve() if a.workspace_json_manifest else None,
                            pipeline_manifest=a.pipeline_manifest if a.pipeline_manifest else None))
