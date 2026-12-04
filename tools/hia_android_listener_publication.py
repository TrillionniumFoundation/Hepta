"""Explicit v3 publication profile; the complete v2 producer/reader stays intact.

Framed bytes alone are reported evidence. A separate same-inode sync readback
must be physically authenticated; neither record reclassifies an old writer.
"""
from __future__ import annotations
from hashlib import sha256
import re
from . import hia_android_listener_recovery as prior

PROFILE = "exclusive-framed-sync-readback-v3"
V2_JAVA = (53859, "2308eda84765827b6d379f46b391756927046c5fd186593d75110fb9c315ab2f")
MARKER_BYTES = 88
RECORD_LIMIT = 16384 + MARKER_BYTES
ORIGINAL_ELF = prior.ORIGINAL_ELF
AUTHORITY = prior.AUTHORITY
CERTIFICATE_SHA256 = prior.CERTIFICATE_SHA256
SESSION_NS, CONNECTION_NS, MAX_CONNECTIONS = prior.SESSION_NS, prior.CONNECTION_NS, prior.MAX_CONNECTIONS
need, exact, pin, canonical, unique = prior.need, prior.exact, prior.pin, prior.canonical, prior.unique
original_build, recovery_inventory, recovery_state, signature = (
    prior.original_build, prior.recovery_inventory, prior.recovery_state, prior.signature)


def java_changes(baseline):
    exact(baseline, V2_JAVA, "complete previous v2 generated Java")
    start=baseline.index(b"    private void listenerRecord(")
    end=baseline.index(b"    private int bootCount(",start)
    return (
        (b'"hepta.hia.android-listener-observer.v2".equals(observer.getString("schema"))',
         b'"hepta.hia.android-listener-observer.v3".equals(observer.getString("schema"))'),
        (b'observer.getInt("android_version_code")==2 &&',
         b'observer.getInt("android_version_code")==3 &&\n                HiaListenerPublication.PROFILE.equals(observer.getString("record_publication_profile")) &&'),
        (baseline[start:end], JAVA_PUBLICATION_METHODS.encode()),
        (b'"lan_start".equals(operation)||"lan_stop".equals(operation),"recovery-only operation domain");',
         b'"lan_start".equals(operation)||"lan_stop".equals(operation)||\n                "listener_record_observe".equals(operation),"recovery-only operation domain");'),
        (b'        if ("lan_start".equals(operation))\n',
         b'        if ("listener_record_observe".equals(operation))\n            return answer.put("status","LISTENER_RECORD_OBSERVED")\n                    .put("record_readback",listenerRecordReadback(intent.getStringExtra("record_name")));\n        if ("lan_start".equals(operation))\n'),
    )


def java_source(original, recovery_raw):
    baseline=prior.java_source(original,recovery_raw)
    output=baseline;applied=[]
    for old,new in java_changes(baseline):
        output=prior._change(output,old,new,applied)
    prior.inverse(output,baseline,applied)
    return output


def android_manifest(original):
    baseline=prior.android_manifest(original);output=baseline;changes=[]
    for old,new in ((b'android:versionCode="2"',b'android:versionCode="3"'),
                    (b'android:versionName="2.0-listener-recovery"',b'android:versionName="3.0-exclusive-listener-records"')):
        output=prior._change(output,old,new,changes)
    prior.inverse(output,baseline,changes)
    return output


def application(original,generated,helper,recovery_raw,source_manifest_sha256,publication_source):
    prior.exact(original,AUTHORITY,"whole unchanged historical business authority")
    document=unique(prior.application(original,generated,helper,recovery_raw,source_manifest_sha256))
    document.update(schema="hepta.hia.android-listener-observer.v3",android_version_code=3,
        current_publication_source=pin(publication_source),record_publication_profile=PROFILE,
        original_publication_failure="UNKNOWN",partial_record_retry_permitted=False,
        full_frame_is_durability_receipt=False,separate_same_inode_sync_readback_required=True)
    return canonical(document)


def record_payload(raw):
    """Strict complete frame, without granting physical or durability authority."""
    need(type(raw) is bytes and MARKER_BYTES+3<=len(raw)<=RECORD_LIMIT,"bounded complete v3 frame")
    body=raw[:-MARKER_BYTES]
    need(body.startswith(b"{") and body.endswith(b"}\n") and b"\n" not in body[:-1] and
         b"\r" not in body[:-1],"complete one-line original record JSON")
    tail=b"HIALISTENER03:"+format(len(body),"08x").encode()+b":"+sha256(body).hexdigest().encode()+b"\n"
    need(len(tail)==MARKER_BYTES and raw==body+tail,"whole payload length/SHA-bound commit marker")
    document=unique(body,16384)
    need(type(document) is dict,"record object")
    return body


def read_listener_record(raw):
    return unique(record_payload(raw),16384)


def read_listener_terminal(origin_raw,terminal_raw,stop_raw=None):
    bodies=(record_payload(origin_raw),record_payload(terminal_raw),
            record_payload(stop_raw) if stop_raw is not None else None)
    result=prior.read_listener_terminal(*bodies)
    result["payloads"]={key:result[key] for key in ("origin","terminal","stop")}
    result.update(origin=pin(origin_raw),terminal=pin(terminal_raw),
                  stop=pin(stop_raw) if stop_raw is not None else None,
                  record_publication_profile=PROFILE,durability_authenticated=False,
                  original_writer_outcome_reclassified=False)
    return result


def read_record_observation(raw,observation_raw,*,record_name,observer_sha256,process_id,boot_count):
    body=record_payload(raw);record=unique(body,16384)
    need(type(record_name) is str and re.fullmatch(r"lan-listener-[0-9a-f]{32}-(origin|stop|terminal)\.json",record_name),
         "exact immutable record name")
    prior.digest(observer_sha256,"current observer")
    prior.integer(process_id,1,2**31-1,"current process")
    prior.integer(boot_count,0,2**31-1,"current boot")
    result=unique(observation_raw,16384)
    need(type(result) is dict and set(result)=={"operation","bundle_sha256","status","record_readback"} and
         result["operation"]=="listener_record_observe" and result["status"]=="LISTENER_RECORD_OBSERVED" and
         result["bundle_sha256"]==AUTHORITY[1],"explicit current recovery-read response")
    row=result["record_readback"]
    fields={"schema","record_name","record_profile","raw_bytes","raw_sha256","payload_bytes","payload_sha256",
        "reader_process_id","reader_boot_count","started_elapsed_ns","ended_elapsed_ns","read_limit_ns",
        "same_inode_full_read","record_fsync_complete","parent_fsync_complete","descriptor_closed",
        "original_writer_outcome_reclassified","native_reexecuted","business_state_written","listener_observer_sha256"}
    need(type(row) is dict and set(row)==fields and row["schema"]=="hepta.hia.android-listener-record-readback.v3" and
         row["record_name"]==record_name and row["record_profile"]==PROFILE,"closed v3 durability evidence")
    for key,value in (("raw_bytes",len(raw)),("payload_bytes",len(body)),("reader_process_id",process_id),
                      ("reader_boot_count",boot_count),("read_limit_ns",CONNECTION_NS)):
        prior.integer(row[key],value,value,key)
    need(row["raw_sha256"]==sha256(raw).hexdigest() and row["payload_sha256"]==sha256(body).hexdigest() and
         row["listener_observer_sha256"]==observer_sha256==record["listener_observer_sha256"],
         "complete same record and current source binding")
    need(record.get("schema") in {"hepta.hia.android-listener-origin.v2","hepta.hia.android-listener-stop.v2",
         "hepta.hia.android-listener-terminal.v2"},"registered original listener payload schema")
    need(record_name=="lan-listener-"+record["instance"]+"-"+
         record["schema"].removeprefix("hepta.hia.android-listener-").removesuffix(".v2")+".json" and
         record["boot_count"]==boot_count and type(record["boot_count"]) is int,"same record identity and boot")
    started=prior.integer(row["started_elapsed_ns"],0,2**63-1,"read start")
    ended=prior.integer(row["ended_elapsed_ns"],started,2**63-1,"read end")
    need(ended-started<CONNECTION_NS,"bounded observed recovery read")
    for key in ("same_inode_full_read","record_fsync_complete","parent_fsync_complete","descriptor_closed"):
        need(row[key] is True,"explicit completed original recovery read: "+key)
    for key in ("original_writer_outcome_reclassified","native_reexecuted","business_state_written"):
        need(row[key] is False,"recovery scope: "+key)
    return {"record":pin(raw),"observation":pin(observation_raw),"reported":row,"reported_only":True,
            "physical_authentication_required":True,"old_writer_reclassified":False,"device_qualified":False}


# The complete generated method block is a normal source literal, appended below.

JAVA_PUBLICATION_METHODS = '    private HiaListenerPublication.Storage listenerStorage() {\n        final File root=getFilesDir();\n        return new HiaListenerPublication.Storage() {\n            private HiaListenerPublication.Stored opened(String name,boolean create) throws Exception {\n                HiaListenerPublication.recordName(name);\n                final File target=new File(root,name);\n                int flags=android.system.OsConstants.O_NOFOLLOW|android.system.OsConstants.O_CLOEXEC;\n                flags|=create?android.system.OsConstants.O_RDWR|android.system.OsConstants.O_CREAT|\n                        android.system.OsConstants.O_EXCL:android.system.OsConstants.O_RDONLY;\n                final java.io.FileDescriptor fd=android.system.Os.open(target.getAbsolutePath(),flags,0600);\n                final android.system.StructStat initial;\n                try {\n                    initial=android.system.Os.fstat(fd);\n                    require(android.system.OsConstants.S_ISREG(initial.st_mode) && initial.st_nlink==1 &&\n                            (!create||initial.st_size==0),"exclusive ordinary immutable listener file");\n                } catch(Exception failure) { android.system.Os.close(fd);throw failure; }\n                final boolean writable=create;\n                return new HiaListenerPublication.Stored() {\n                    boolean closed;\n                    android.system.StructStat check() throws Exception {\n                        require(!closed,"owned listener descriptor remains open");\n                        android.system.StructStat current=android.system.Os.fstat(fd);\n                        android.system.StructStat path=android.system.Os.lstat(target.getAbsolutePath());\n                        require(current.st_dev==initial.st_dev&&current.st_ino==initial.st_ino&&\n                                current.st_mode==initial.st_mode&&current.st_nlink==1&&\n                                current.st_uid==initial.st_uid&&current.st_gid==initial.st_gid&&\n                                current.st_size>=0&&current.st_size<=HiaListenerPublication.RECORD_LIMIT&&\n                                path.st_dev==current.st_dev&&path.st_ino==current.st_ino&&\n                                path.st_mode==current.st_mode&&path.st_nlink==current.st_nlink&&\n                                path.st_uid==current.st_uid&&path.st_gid==current.st_gid&&\n                                path.st_size==current.st_size&&path.st_mtime==current.st_mtime&&\n                                path.st_ctime==current.st_ctime,"same full listener descriptor and pathname");\n                        return current;\n                    }\n                    public void write(byte[] bytes) throws Exception {\n                        require(writable,"read-only recovery never writes a record");\n                        android.system.StructStat before=check();\n                        require(bytes.length<=HiaListenerPublication.RECORD_LIMIT-before.st_size,\n                                "complete bounded record append");\n                        require(android.system.Os.lseek(fd,0,android.system.OsConstants.SEEK_END)==before.st_size,\n                                "append to original exclusive record");\n                        int offset=0;\n                        while(offset<bytes.length) {\n                            int count=android.system.Os.write(fd,bytes,offset,bytes.length-offset);\n                            require(count>0&&count<=bytes.length-offset,"bounded positive record write");offset+=count;\n                        }\n                        require(check().st_size==before.st_size+bytes.length,"whole appended record extent");\n                    }\n                    public byte[] readAll() throws Exception {\n                        android.system.StructStat before=check();\n                        byte[] bytes=new byte[(int)before.st_size];\n                        require(android.system.Os.lseek(fd,0,android.system.OsConstants.SEEK_SET)==0,\n                                "same original descriptor read from zero");\n                        int offset=0;\n                        while(offset<bytes.length) {\n                            int count=android.system.Os.read(fd,bytes,offset,bytes.length-offset);\n                            require(count>0&&count<=bytes.length-offset,"complete original record read");offset+=count;\n                        }\n                        require(android.system.Os.read(fd,new byte[1],0,1)<=0,"complete original record EOF");\n                        android.system.StructStat after=check();\n                        require(before.st_size==after.st_size&&before.st_mtime==after.st_mtime&&\n                                before.st_ctime==after.st_ctime,"record stable across same-inode read");\n                        return bytes;\n                    }\n                    public void sync() throws Exception { check();android.system.Os.fsync(fd);check(); }\n                    public void close() throws Exception {\n                        require(!closed,"one owned listener close");closed=true;android.system.Os.close(fd);\n                    }\n                };\n            }\n            public HiaListenerPublication.Stored createExclusive(String name) throws Exception { return opened(name,true); }\n            public HiaListenerPublication.Stored openExisting(String name) throws Exception { return opened(name,false); }\n            public void syncDirectory() throws Exception {\n                java.io.FileDescriptor directory=android.system.Os.open(root.getAbsolutePath(),\n                        android.system.OsConstants.O_RDONLY|android.system.OsConstants.O_NONBLOCK|\n                        android.system.OsConstants.O_NOFOLLOW|android.system.OsConstants.O_CLOEXEC,0);\n                try {\n                    android.system.StructStat first=android.system.Os.fstat(directory);\n                    require(android.system.OsConstants.S_ISDIR(first.st_mode),"listener parent is a directory");\n                    android.system.Os.fsync(directory);\n                    android.system.StructStat after=android.system.Os.fstat(directory);\n                    android.system.StructStat path=android.system.Os.lstat(root.getAbsolutePath());\n                    require(first.st_dev==after.st_dev&&first.st_ino==after.st_ino&&\n                            after.st_dev==path.st_dev&&after.st_ino==path.st_ino&&\n                            android.system.OsConstants.S_ISDIR(path.st_mode),"same listener parent after sync");\n                } finally { android.system.Os.close(directory); }\n            }\n        };\n    }\n    private void listenerRecord(String name,JSONObject value) throws Exception {\n        HiaListenerPublication.publish(listenerStorage(),name,\n                (value.toString()+"\\n").getBytes(StandardCharsets.UTF_8));\n    }\n    private JSONObject listenerRecordReadback(String name) throws Exception {\n        long started=SystemClock.elapsedRealtimeNanos();\n        listenerObserver();\n        HiaListenerPublication.Observation observation=HiaListenerPublication.observe(listenerStorage(),name);\n        byte[] raw=observation.original(),payload=observation.payload();\n        JSONObject original=new JSONObject(new String(payload,StandardCharsets.UTF_8));\n        String schema=original.getString("schema");\n        require(schema.equals("hepta.hia.android-listener-origin.v2")||\n                schema.equals("hepta.hia.android-listener-stop.v2")||\n                schema.equals("hepta.hia.android-listener-terminal.v2"),"registered original listener payload schema");\n        require(name.equals("lan-listener-"+original.getString("instance")+"-"+\n                    schema.substring("hepta.hia.android-listener-".length()).replace(".v2","")+".json")&&\n                original.getString("listener_observer_sha256").equals(hash(asset("listener-observer.json"))),\n                "same record instance and explicit current observer source");\n        long ended=SystemClock.elapsedRealtimeNanos();\n        require(ended>=started&&ended-started<LAN_CONNECTION_NS,"bounded original record-read allowance");\n        return new JSONObject().put("schema","hepta.hia.android-listener-record-readback.v3")\n                .put("record_name",name).put("record_profile",HiaListenerPublication.PROFILE)\n                .put("raw_bytes",raw.length).put("raw_sha256",hash(raw))\n                .put("payload_bytes",payload.length).put("payload_sha256",hash(payload))\n                .put("reader_process_id",android.os.Process.myPid()).put("reader_boot_count",bootCount())\n                .put("started_elapsed_ns",started).put("ended_elapsed_ns",ended)\n                .put("read_limit_ns",LAN_CONNECTION_NS).put("same_inode_full_read",true)\n                .put("record_fsync_complete",true).put("parent_fsync_complete",true)\n                .put("descriptor_closed",true).put("original_writer_outcome_reclassified",false)\n                .put("native_reexecuted",false).put("business_state_written",false)\n                .put("listener_observer_sha256",hash(asset("listener-observer.json")));\n    }\n'
